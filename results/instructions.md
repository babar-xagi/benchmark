# Generated instructions

Selected instructions in the exported functions, from GNU objdump. These are static excerpts. Calls to helpers and runtime paths can contain other instructions.

## blood

```asm
bench_mix
  a3e6:  xor    %ecx,%ecx
  a413:  shr    $0x11,%r8
  a41a:  imul   $0x19660d,%r8,%rsi
bench_lanes
  9db2:  xor    %eax,%eax
  9df3:  shr    $0x11,%r8
  9dfa:  imul   $0x19660d,%r8,%rsi
bench_select
  a97f:  xor    %eax,%eax
  aa16:  cmovb  %r9,%rdi
bench_sum
  b06f:  xor    %eax,%eax
  b1a0:  vpaddq (%r15,%r8,1),%ymm3,%ymm0
  b260:  add    (%r15,%r10,8),%r8
bench_matrix
  a02f:  shr    $0x30,%rax
  a15e:  xor    %eax,%eax
  a173:  imul   %rax,%rsi
  a18c:  cmovb  %r14,%rcx
  a19a:  cmovae %rsi,%rcx
  a1c9:  cmova  %rbx,%rdi
  a24a:  cmove  %rax,%rsi
  a270:  vmulpd -0x60(%r8,%rcx,8),%ymm1,%ymm2
  a28b:  vaddpd -0x60(%r15,%rcx,8),%ymm2,%ymm2
  a2fa:  vmulsd (%r9,%rdi,8),%xmm0,%xmm1
  a304:  vaddsd (%r10,%rdi,8),%xmm1,%xmm1
bench_triad
  b55a:  shr    $0x30,%rax
  b661:  cmovae %r9,%rax
  b66b:  xor    %eax,%eax
  b69b:  cmovne %rcx,%rdx
  b6b0:  vmulpd (%r14,%rcx,8),%ymm0,%ymm1
  b6cb:  vaddpd (%r12,%rcx,8),%ymm1,%ymm1
  b729:  vmulsd (%r14,%rax,8),%xmm0,%xmm1
  b733:  vaddsd (%r12,%rax,8),%xmm1,%xmm1
```

## ReleaseSafe

```asm
bench_mix
  6580b:  xor    %edx,%edx
  65833:  shr    $0x11,%r8
  6583a:  imul   $0x19660d,%r8,%rax
bench_lanes
  656fe:  vpaddq -0x628e6(%rip),%ymm0,%ymm0        # 2e20 <Thread.LinuxThreadImpl.tls_thread_id.1+0x2e14>
  65715:  xor    %eax,%eax
  65739:  vpmuludq %ymm1,%ymm0,%ymm2
bench_select
  653d4:  xor    %r8d,%r8d
  65403:  cmovb  %r11,%rax
bench_sum
  65324:  xor    %eax,%eax
  65370:  add    (%rdi,%r10,8),%rax
bench_matrix
  650ea:  xor    %r15d,%r15d
  650f4:  imul   %rdi,%r15
  65142:  vmulsd (%r12,%rcx,8),%xmm0,%xmm1
  65148:  vaddsd (%r9,%rcx,8),%xmm1,%xmm1
bench_triad
  65299:  xor    %eax,%eax
  652ba:  vmulsd (%rdx,%rax,8),%xmm0,%xmm1
  652bf:  vaddsd (%rdi,%rax,8),%xmm1,%xmm1
```

## ReleaseFast

```asm
bench_mix
  271b:  xor    %edx,%edx
  2743:  shr    $0x11,%r8
  274a:  imul   $0x19660d,%r8,%rax
bench_lanes
  260e:  vpaddq -0x2116(%rip),%ymm0,%ymm0        # 500 <bench_sort-0x12b0>
  2625:  xor    %eax,%eax
  2649:  vpmuludq %ymm1,%ymm0,%ymm2
bench_select
  22e4:  xor    %r8d,%r8d
  2313:  cmovb  %r11,%rax
bench_sum
  2234:  xor    %eax,%eax
  2280:  add    (%rdi,%r10,8),%rax
bench_matrix
  1e42:  xor    %ecx,%ecx
  1e65:  imul   %rdi,%rsi
  1ea0:  vmulsd -0x18(%r12,%r11,8),%xmm0,%xmm1
  1ea7:  vaddsd -0x18(%r8,%r11,8),%xmm1,%xmm1
bench_triad
  2118:  xor    %ecx,%ecx
  2130:  vmulsd (%rdx,%rcx,8),%xmm0,%xmm1
  2135:  vaddsd (%rdi,%rcx,8),%xmm1,%xmm1
```
