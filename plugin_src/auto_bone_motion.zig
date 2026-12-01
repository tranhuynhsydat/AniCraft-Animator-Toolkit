//! AniCraft ABI v1 Plug-in: Auto Walk / Run / Talk on Armature Bones
//! Compatible with any rigged character using Vietnamese (Dui_Trai, OngChan_Trai, Giay_Trai,
//! BapTay_Trai, CangTay_Trai, Co_Dau...) or English (Thigh_L, Shin_L, Foot_L, UpperArm_L, Head...) bone names.

const std = @import("std");

const MANIFEST: []const u8 =
    \\{
    \\  "id": "vn.toolphim.autobonemotion",
    \\  "name": "AniCraft-Animator-Toolkit",
    \\  "version": "1.1.0",
    \\  "kind": "command",
    \\  "author": "TOOL_LM_PHIM",
    \\  "description": "Tu dong tao keyframe Di bo / Chay / Nhay / Danh dam / Dung noi tren bo xuong.",
    \\  "selection": "optional",
    \\  "params": {
    \\    "mode":   {"type": "choice", "options": ["walk", "run", "jump", "fight", "talk", "reset"], "default": "walk", "label": "Kieu"},
    \\    "cycles": {"type": "int",  "min": 1, "max": 8,   "default": 2,  "label": "So nhip"},
    \\    "step":   {"type": "int",  "min": 3, "max": 20,  "default": 7,  "label": "Frame/nhip"},
    \\    "stride": {"type": "number", "min": 0, "max": 150, "default": 50, "label": "Buoc tien (px)"}
    \\  }
    \\}
;

extern "anicraft" fn call(req_ptr: u32, req_len: u32) u32;
extern "anicraft" fn response(dst_ptr: u32, dst_cap: u32) u32;

// 4 MiB bump heap for ac_alloc & JSON responses
var heap_buf: [4 * 1024 * 1024]u8 = undefined;
var heap_top: usize = 0;

var req_scratch: [8192]u8 = undefined;
var resp_scratch: [512 * 1024]u8 = undefined;

export fn ac_abi_version() i32 {
    return 1;
}

export fn ac_manifest() i64 {
    const ptr: u64 = @intFromPtr(MANIFEST.ptr);
    const len: u64 = MANIFEST.len;
    return @bitCast((len << 32) | ptr);
}

export fn ac_alloc(size: i32) i32 {
    if (size <= 0) return 0;
    const sz: usize = @intCast(size);
    const aligned = (heap_top + 7) & ~@as(usize, 7);
    if (aligned + sz > heap_buf.len) return 0;
    const p = @intFromPtr(&heap_buf[aligned]);
    heap_top = aligned + sz;
    return @intCast(p);
}

fn hostCall(req: []const u8) []const u8 {
    const n = call(@intFromPtr(req.ptr), @intCast(req.len));
    const cap: usize = @min(@as(usize, n), resp_scratch.len);
    const got = response(@intFromPtr(&resp_scratch[0]), @intCast(cap));
    return resp_scratch[0..got];
}

fn logMsg(msg: []const u8) void {
    var fbs = std.io.fixedBufferStream(&req_scratch);
    const w = fbs.writer();
    w.writeAll("{\"op\":\"log\",\"message\":\"") catch return;
    for (msg) |ch| {
        if (ch == '"' or ch == '\\') w.writeByte('\\') catch return;
        w.writeByte(ch) catch return;
    }
    w.writeAll("\"}") catch return;
    _ = hostCall(fbs.getWritten());
}

fn runCmd(id: []const u8, params_json: []const u8) bool {
    var fbs = std.io.fixedBufferStream(&req_scratch);
    const w = fbs.writer();
    w.print("{{\"op\":\"command\",\"id\":\"{s}\",\"params\":{s}}}", .{ id, params_json }) catch return false;
    const resp = hostCall(fbs.getWritten());
    return std.mem.indexOf(u8, resp, "\"ok\":true") != null;
}

fn sendPoseAngle(layer_id: i64, frame: i64, bone_id: i64, angle: f64) void {
    if (bone_id <= 0) return;
    var buf: [256]u8 = undefined;
    const p = std.fmt.bufPrint(
        &buf,
        "{{\"layer\":{d},\"frame\":{d},\"bone\":{d},\"angle\":{d:.2}}}",
        .{ layer_id, frame, bone_id, angle },
    ) catch return;
    _ = runCmd("bone.pose", p);
}

fn sendPoseMove(layer_id: i64, frame: i64, dx: f64, dy: f64) void {
    if (@abs(dx) < 0.001 and @abs(dy) < 0.001) return;
    var buf: [256]u8 = undefined;
    const p = std.fmt.bufPrint(
        &buf,
        "{{\"layer\":{d},\"frame\":{d},\"dx\":{d:.2},\"dy\":{d:.2}}}",
        .{ layer_id, frame, dx, dy },
    ) catch return;
    _ = runCmd("bone.pose", p);
}

fn sendEase(layer_id: i64, frame: i64, ease: []const u8) void {
    var buf: [192]u8 = undefined;
    const p = std.fmt.bufPrint(
        &buf,
        "{{\"layer\":{d},\"frame\":{d},\"easing\":\"{s}\"}}",
        .{ layer_id, frame, ease },
    ) catch return;
    _ = runCmd("timeline.set_easing", p);
}

const Bones = struct {
    arm_layer: i64 = 0,
    facing: f64 = -1.0, // -1 left, +1 right
    head: i64 = 0,
    l_thigh: i64 = 0,
    r_thigh: i64 = 0,
    l_shin: i64 = 0,
    r_shin: i64 = 0,
    l_shoe: i64 = 0,
    r_shoe: i64 = 0,
    l_uarm: i64 = 0,
    r_uarm: i64 = 0,
    l_farm: i64 = 0,
    r_farm: i64 = 0,
    l_hand: i64 = 0,
    r_hand: i64 = 0,
};

fn normMatches(raw_name: []const u8, needles: []const []const u8) bool {
    var lower_buf: [128]u8 = undefined;
    var n: usize = 0;
    for (raw_name) |ch| {
        if (n >= lower_buf.len) break;
        if ((ch >= 'a' and ch <= 'z') or (ch >= '0' and ch <= '9')) {
            lower_buf[n] = ch;
            n += 1;
        } else if (ch >= 'A' and ch <= 'Z') {
            lower_buf[n] = ch + 32;
            n += 1;
        }
    }
    const clean = lower_buf[0..n];
    for (needles) |nd| {
        if (std.mem.indexOf(u8, clean, nd) != null) return true;
    }
    return false;
}

fn assignBone(b: *Bones, name: []const u8, bid: i64, head_x: f64, tail_x: f64) void {
    if (b.head == 0 and normMatches(name, &.{ "codau", "neck", "head", "dau" })) {
        b.head = bid;
    } else if (b.l_thigh == 0 and normMatches(name, &.{ "duitrai", "lthigh", "thighl", "leftthigh" })) {
        b.l_thigh = bid;
    } else if (b.r_thigh == 0 and normMatches(name, &.{ "duiphai", "rthigh", "thighr", "rightthigh" })) {
        b.r_thigh = bid;
    } else if (b.l_shin == 0 and normMatches(name, &.{ "ongchantrai", "lshin", "shinl", "leftshin", "lcalf" })) {
        b.l_shin = bid;
    } else if (b.r_shin == 0 and normMatches(name, &.{ "ongchanphai", "rshin", "shinr", "rightshin", "rcalf" })) {
        b.r_shin = bid;
    } else if (b.l_shoe == 0 and normMatches(name, &.{ "giaytrai", "banchantrai", "lfoot", "lshoe", "footl" })) {
        b.l_shoe = bid;
        b.facing = if (tail_x <= head_x) -1.0 else 1.0;
    } else if (b.r_shoe == 0 and normMatches(name, &.{ "giayphai", "banchanphai", "rfoot", "rshoe", "footr" })) {
        b.r_shoe = bid;
        b.facing = if (tail_x <= head_x) -1.0 else 1.0;
    } else if (b.l_uarm == 0 and normMatches(name, &.{ "baptaytrai", "lupperarm", "upperarml", "leftarm" })) {
        b.l_uarm = bid;
    } else if (b.r_uarm == 0 and normMatches(name, &.{ "baptayphai", "rupperarm", "upperarmr", "rightarm" })) {
        b.r_uarm = bid;
    } else if (b.l_farm == 0 and normMatches(name, &.{ "cangtaytrai", "lforearm", "forearml" })) {
        b.l_farm = bid;
    } else if (b.r_farm == 0 and normMatches(name, &.{ "cangtayphai", "rforearm", "forearmr" })) {
        b.r_farm = bid;
    } else if (b.l_hand == 0 and normMatches(name, &.{ "bantaytrai", "lhand", "handl" })) {
        b.l_hand = bid;
    } else if (b.r_hand == 0 and normMatches(name, &.{ "bantayphai", "rhand", "handr" })) {
        b.r_hand = bid;
    }
}

fn jsonFloat(v: std.json.Value) f64 {
    return switch (v) {
        .float => |x| x,
        .integer => |x| @floatFromInt(x),
        else => 0.0,
    };
}

fn jsonInt(v: std.json.Value, fallback: i64) i64 {
    return switch (v) {
        .integer => |x| x,
        .float => |x| @intFromFloat(x),
        else => fallback,
    };
}

export fn ac_run(params_ptr: u32, params_len: u32) i32 {
    var fba = std.heap.FixedBufferAllocator.init(heap_buf[heap_top..]);
    const alloc = fba.allocator();

    const raw_params: []const u8 = if (params_ptr != 0 and params_len > 0)
        @as([*]const u8, @ptrFromInt(params_ptr))[0..params_len]
    else
        "{}";

    const p_parsed = std.json.parseFromSlice(std.json.Value, alloc, raw_params, .{}) catch {
        logMsg("Invalid params JSON");
        return 1;
    };
    const po = p_parsed.value.object;
    const mode = if (po.get("mode")) |v| (if (v == .string) v.string else "walk") else "walk";
    const cycles: i64 = @max(1, @min(8, if (po.get("cycles")) |v| jsonInt(v, 2) else 2));
    const step: i64 = @max(3, @min(20, if (po.get("step")) |v| jsonInt(v, 7) else 7));
    const stride: f64 = if (po.get("stride")) |v| jsonFloat(v) else 50.0;

    // 1. Read document frame & frame count
    const doc_resp = hostCall("{\"op\":\"document\"}");
    const doc_parsed = std.json.parseFromSlice(std.json.Value, alloc, doc_resp, .{}) catch {
        logMsg("Failed to read document state");
        return 1;
    };
    const doc_res = doc_parsed.value.object.get("result") orelse {
        logMsg("Missing document result");
        return 1;
    };
    const cur_frame: i64 = if (doc_res.object.get("frame")) |v| jsonInt(v, 0) else 0;
    const total_frames: i64 = if (doc_res.object.get("frames")) |v| jsonInt(v, 1) else 1;

    // 2. Read bone.info
    const bone_resp = hostCall("{\"op\":\"command\",\"id\":\"bone.info\",\"params\":{}}");
    const bone_parsed = std.json.parseFromSlice(std.json.Value, alloc, bone_resp, .{}) catch {
        logMsg("Failed to parse bone.info");
        return 1;
    };
    const b_res = bone_parsed.value.object.get("result") orelse {
        logMsg("bone.info failed");
        return 1;
    };
    const arms = (b_res.object.get("armatures") orelse {
        logMsg("Khong tim thay bo xuong nao tren Scene!");
        return 1;
    }).array.items;

    if (arms.len == 0) {
        logMsg("Chua co bo xuong (Armature) nao tren scene. Hay gan xuong truoc!");
        return 1;
    }

    const arm = arms[0].object;
    var b = Bones{};
    b.arm_layer = (arm.get("layer") orelse {
        logMsg("Armature missing layer id");
        return 1;
    }).integer;
    const bone_items = (arm.get("bones") orelse return 1).array.items;
    for (bone_items) |item| {
        const bo = item.object;
        const bid = (bo.get("id") orelse continue).integer;
        const bname = if (bo.get("name")) |nv| (if (nv == .string) nv.string else "") else "";
        var hx: f64 = 0.0;
        var tx: f64 = 0.0;
        if (bo.get("head")) |hv| {
            if (hv == .array and hv.array.items.len >= 1) hx = jsonFloat(hv.array.items[0]);
        }
        if (bo.get("tail")) |tv| {
            if (tv == .array and tv.array.items.len >= 1) tx = jsonFloat(tv.array.items[0]);
        }
        assignBone(&b, bname, bid, hx, tx);
    }

    if (std.mem.eql(u8, mode, "reset")) {
        for (bone_items) |item| {
            const bid = (item.object.get("id") orelse continue).integer;
            sendPoseAngle(b.arm_layer, cur_frame, bid, 0.0);
        }
        logMsg("Da dat lai tat ca xuong ve 0 do");
        return 0;
    }

    const fs: f64 = -b.facing; // forward angle sign
    const ts: f64 = b.facing;  // travel x sign

    if (std.mem.eql(u8, mode, "talk")) {
        const need_end = cur_frame + 24;
        if (need_end >= total_frames) {
            var ibuf: [128]u8 = undefined;
            const ip = std.fmt.bufPrint(&ibuf, "{{\"all_layers\":true,\"count\":{d},\"advance\":false}}", .{need_end - total_frames + 1}) catch "";
            _ = runCmd("timeline.insert_frame", ip);
        }
        var f = cur_frame;
        sendPoseAngle(b.arm_layer, f, b.head, -6.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 38.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 52.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 42.0 * fs);
        sendEase(b.arm_layer, f, "SineInOut");

        f += 8;
        sendPoseMove(b.arm_layer, f, 0.0, -2.0);
        sendPoseAngle(b.arm_layer, f, b.head, 5.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 24.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 34.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 16.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 58.0 * fs);
        sendEase(b.arm_layer, f, "SineInOut");

        f += 8;
        sendPoseMove(b.arm_layer, f, 0.0, 2.0);
        sendPoseAngle(b.arm_layer, f, b.head, -5.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 42.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 58.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 36.0 * fs);
        sendEase(b.arm_layer, f, "SineInOut");

        f += 8;
        sendPoseAngle(b.arm_layer, f, b.head, 0.0);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 6.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 16.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 28.0 * fs);
        sendEase(b.arm_layer, f, "CubicOut");
        logMsg("Da tao xong hoat hoa Dung noi chuyen tren bo xuong!");
        return 0;
    }

    if (std.mem.eql(u8, mode, "jump")) {
        const need_end = cur_frame + 22;
        if (need_end >= total_frames) {
            var ibuf: [128]u8 = undefined;
            const ip = std.fmt.bufPrint(&ibuf, "{{\"all_layers\":true,\"count\":{d},\"advance\":false}}", .{need_end - total_frames + 1}) catch "";
            _ = runCmd("timeline.insert_frame", ip);
        }
        var f = cur_frame;
        sendPoseMove(b.arm_layer, f, 0.0, 16.0);
        sendPoseAngle(b.arm_layer, f, b.head, -8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 28.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, -52.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 16.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, 22.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -46.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, -18.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 24.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, -14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 26.0 * fs);
        sendEase(b.arm_layer, f, "CubicInOut");

        f += 5;
        sendPoseMove(b.arm_layer, f, ts * stride * 0.45, -112.0);
        sendPoseAngle(b.arm_layer, f, b.head, 10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 46.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, -68.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, 28.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -62.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 56.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 20.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 48.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 32.0 * fs);
        sendEase(b.arm_layer, f, "CubicOut");

        f += 5;
        sendPoseMove(b.arm_layer, f, ts * stride * 0.35, -22.0);
        sendPoseAngle(b.arm_layer, f, b.head, 4.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 38.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, -64.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, 32.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -58.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 6.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 40.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 26.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 34.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 30.0 * fs);
        sendEase(b.arm_layer, f, "SineInOut");

        f += 6;
        sendPoseMove(b.arm_layer, f, ts * stride * 0.25, 126.0);
        sendPoseAngle(b.arm_layer, f, b.head, -6.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 24.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, -46.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, 14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -40.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 12.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, -10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 22.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, -8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 24.0 * fs);
        sendEase(b.arm_layer, f, "CubicIn");

        f += 6;
        sendPoseMove(b.arm_layer, f, 0.0, -8.0);
        sendPoseAngle(b.arm_layer, f, b.head, 0.0);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 2.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, -2.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 0.0);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, -2.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -2.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 0.0);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 4.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 20.0 * fs);
        sendEase(b.arm_layer, f, "CubicOut");
        logMsg("Da tao xong hoat hoa Nhay bat tren bo xuong!");
        return 0;
    }

    if (std.mem.eql(u8, mode, "fight")) {
        const need_end = cur_frame + 25;
        if (need_end >= total_frames) {
            var ibuf: [128]u8 = undefined;
            const ip = std.fmt.bufPrint(&ibuf, "{{\"all_layers\":true,\"count\":{d},\"advance\":false}}", .{need_end - total_frames + 1}) catch "";
            _ = runCmd("timeline.insert_frame", ip);
        }
        var f = cur_frame;
        sendPoseMove(b.arm_layer, f, 0.0, 6.0);
        sendPoseAngle(b.arm_layer, f, b.head, -5.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 20.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, -24.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, -18.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -22.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, -6.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 36.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 32.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 20.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 74.0 * fs);
        sendEase(b.arm_layer, f, "CubicOut");

        f += 5;
        sendPoseMove(b.arm_layer, f, ts * stride, -4.0);
        sendPoseAngle(b.arm_layer, f, b.head, -8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 26.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, -20.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 6.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, -24.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, -8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 58.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, -10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 72.0 * fs);
        sendEase(b.arm_layer, f, "CubicOut");

        f += 5;
        sendPoseMove(b.arm_layer, f, ts * stride * 0.85, 2.0);
        sendPoseAngle(b.arm_layer, f, b.head, -4.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, -16.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 4.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, -14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -22.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, -6.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, -12.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 24.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 68.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 14.0 * fs);
        sendEase(b.arm_layer, f, "CubicOut");

        f += 6;
        sendPoseMove(b.arm_layer, f, ts * stride * 0.75, -16.0);
        sendPoseAngle(b.arm_layer, f, b.head, 8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 50.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, 8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, -14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -12.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 0.0);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 38.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 28.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, -8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 82.0 * fs);
        sendEase(b.arm_layer, f, "CubicOut");

        f += 9;
        sendPoseMove(b.arm_layer, f, 0.0, 12.0);
        sendPoseAngle(b.arm_layer, f, b.head, 0.0);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 4.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, -4.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 0.0);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, -4.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, -4.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 0.0);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_farm, 18.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 12.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_farm, 32.0 * fs);
        sendEase(b.arm_layer, f, "CubicOut");
        logMsg("Da tao xong combo Danh dam tren bo xuong!");
        return 0;
    }

    // Walk / Run cycle
    const is_run = std.mem.eql(u8, mode, "run");
    const need_end = cur_frame + cycles * 4 * step;
    if (need_end >= total_frames) {
        var ibuf: [128]u8 = undefined;
        const ip = std.fmt.bufPrint(&ibuf, "{{\"all_layers\":true,\"count\":{d},\"advance\":false}}", .{need_end - total_frames + 1}) catch "";
        _ = runCmd("timeline.insert_frame", ip);
    }

    const th_f = (if (is_run) @as(f64, 34.0) else 24.0) * fs;
    const th_b = (if (is_run) @as(f64, -30.0) else -21.0) * fs;
    const kn_str = (if (is_run) @as(f64, -14.0) else -10.0) * fs;
    const kn_lift = (if (is_run) @as(f64, -54.0) else -38.0) * fs;
    const kn_bk = (if (is_run) @as(f64, -40.0) else -26.0) * fs;
    const sh_sw = (if (is_run) @as(f64, 38.0) else 22.0) * fs;
    const sh_bk = (if (is_run) @as(f64, -34.0) else -20.0) * fs;
    const elb = (if (is_run) @as(f64, 56.0) else 18.0) * fs;
    const bob: f64 = if (is_run) 11.0 else 6.0;

    var f = cur_frame;
    var c: i64 = 0;
    while (c < cycles) : (c += 1) {
        sendPoseAngle(b.arm_layer, f, b.head, -3.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, th_f);
        sendPoseAngle(b.arm_layer, f, b.l_shin, kn_str);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, th_b);
        sendPoseAngle(b.arm_layer, f, b.r_shin, kn_bk);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, -8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, sh_bk);
        sendPoseAngle(b.arm_layer, f, b.l_farm, elb * 0.7);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, sh_sw);
        sendPoseAngle(b.arm_layer, f, b.r_farm, elb);
        sendEase(b.arm_layer, f, "SineInOut");

        f += step;
        sendPoseMove(b.arm_layer, f, ts * stride, -bob);
        sendPoseAngle(b.arm_layer, f, b.head, 2.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 2.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, kn_str * 0.5);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 0.0);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, 14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, kn_lift);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 0.0);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 0.0);
        sendEase(b.arm_layer, f, "SineInOut");

        f += step;
        sendPoseMove(b.arm_layer, f, ts * stride, bob);
        sendPoseAngle(b.arm_layer, f, b.head, -3.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, th_b);
        sendPoseAngle(b.arm_layer, f, b.l_shin, kn_bk);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, -8.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, th_f);
        sendPoseAngle(b.arm_layer, f, b.r_shin, kn_str);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, sh_sw);
        sendPoseAngle(b.arm_layer, f, b.l_farm, elb);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, sh_bk);
        sendPoseAngle(b.arm_layer, f, b.r_farm, elb * 0.7);
        sendEase(b.arm_layer, f, "SineInOut");

        f += step;
        sendPoseMove(b.arm_layer, f, ts * stride, -bob);
        sendPoseAngle(b.arm_layer, f, b.head, 2.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_thigh, 14.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.l_shin, kn_lift);
        sendPoseAngle(b.arm_layer, f, b.l_shoe, 10.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_thigh, 2.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_shin, kn_str * 0.5);
        sendPoseAngle(b.arm_layer, f, b.r_shoe, 0.0);
        sendPoseAngle(b.arm_layer, f, b.l_uarm, 2.0 * fs);
        sendPoseAngle(b.arm_layer, f, b.r_uarm, 2.0 * fs);
        sendEase(b.arm_layer, f, "SineInOut");
        f += step;
    }

    sendPoseMove(b.arm_layer, f, ts * stride * 0.8, bob);
    sendPoseAngle(b.arm_layer, f, b.head, 0.0);
    sendPoseAngle(b.arm_layer, f, b.l_thigh, 2.0 * fs);
    sendPoseAngle(b.arm_layer, f, b.l_shin, -2.0 * fs);
    sendPoseAngle(b.arm_layer, f, b.l_shoe, 0.0);
    sendPoseAngle(b.arm_layer, f, b.r_thigh, -2.0 * fs);
    sendPoseAngle(b.arm_layer, f, b.r_shin, -2.0 * fs);
    sendPoseAngle(b.arm_layer, f, b.r_shoe, 0.0);
    sendPoseAngle(b.arm_layer, f, b.l_uarm, 4.0 * fs);
    sendPoseAngle(b.arm_layer, f, b.l_farm, 14.0 * fs);
    sendPoseAngle(b.arm_layer, f, b.r_uarm, 8.0 * fs);
    sendPoseAngle(b.arm_layer, f, b.r_farm, 20.0 * fs);
    sendEase(b.arm_layer, f, "CubicOut");

    logMsg("Da tao xong chu ky buoc di/chay tren bo xuong!");
    return 0;
}
