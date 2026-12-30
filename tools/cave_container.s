// Replaces _container_system_path_for_identifier(identifier, &err) in BaseBoard's
// libraryPath getter: return a fixed C string instead of asking containermanagerd.
// Site 0x18fe19050 (bl), continuation 0x18fe19054 (mov x20,x0).
// Layout is hard-coded for cave VA 0x18f2fc030 (page 0x18f2fc000, string at +0x40):
//   0x90000000  adrp x0, #0                     ; page of cave
//   0x91010000  add  x0, x0, #0x40              ; L_str
//   0xd65f03c0  ret
//   0xd503201f  nop  (placeholder rewritten by patch3.py into `b cont`)
.text
.globl _cave
.p2align 2
_cave:
    .inst 0x90000000
    .inst 0x91010000
    .inst 0xd65f03c0
    .inst 0xd503201f
L_str:
    .asciz "/private/var/mobile"
