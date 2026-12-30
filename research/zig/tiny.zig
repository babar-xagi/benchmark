extern "c" fn write(fd: i32, p: [*]const u8, n: usize) isize;
pub fn main() void {
    if (write(1, "ready\n", 6) != 6) @trap();
}
