"""Create an instrumented copy of the original interpreter for differential testing.

Changes (semantics otherwise untouched):
  * step counter; halt prints steps/a/c/d to stderr
  * step limit (argv[2]) exits with status 2 instead of running forever
  * invalid instruction fetch exits with status 3 instead of spinning
The original file orig_malbolge.c is never modified.
"""
import re, pathlib
src = pathlib.Path("orig_malbolge.c").read_text(encoding="latin-1")
start = src.index("void exec( unsigned short *mem )\n{")
end = src.index("#ifdef __GNUC__", start)
new_exec = r'''void exec( unsigned short *mem )
{
  unsigned short a = 0, c = 0, d = 0;
  int x;
  unsigned long steps = 0;
  unsigned long limit = g_limit;
  for (;;)
  {
    if ( steps >= limit ) { fprintf(stderr, "STEPLIMIT steps=%lu a=%u c=%u d=%u\n", steps, a, c, d); exit(2); }
    if ( mem[c] < 33 || mem[c] > 126 ) { fprintf(stderr, "INVALID steps=%lu a=%u c=%u d=%u\n", steps, a, c, d); exit(3); }
    steps++;
    switch ( xlat1[( mem[c] - 33 + c ) % 94] )
    {
      case 'j': d = mem[d]; break;
      case 'i': c = mem[d]; break;
      case '*': a = mem[d] = mem[d] / 3 + mem[d] % 3 * 19683; break;
      case 'p': a = mem[d] = op( a, mem[d] ); break;
      case '<':
#if '\n' != 10
        if ( x == 10 ) putc( '\n', stdout ); else
#endif
        putc( a, stdout );
        break;
      case '/':
        x = getc( stdin );
#if '\n' != 10
        if ( x == '\n' ) a = 10; else
#endif
        if ( x == EOF ) a = 59048; else a = x;
        break;
      case 'v': fprintf(stderr, "HALT steps=%lu a=%u c=%u d=%u\n", steps, a, c, d); return;
    }
    mem[c] = xlat2[mem[c] - 33];
    if ( c == 59048 ) c = 0; else c++;
    if ( d == 59048 ) d = 0; else d++;
  }
}

'''
out = src[:start] + new_exec + src[end:]
# global limit + argv[2]
out = out.replace("int main( int argc, char **argv )\n{", "static unsigned long g_limit = 1000000000UL;\n\nint main( int argc, char **argv )\n{", 1)
out = out.replace("  if ( argc != 2 )", "  if ( argc == 3 ) g_limit = strtoul( argv[2], NULL, 10 );\n  if ( argc != 2 && argc != 3 )", 1)
pathlib.Path("instr_malbolge.c").write_text(out, encoding="latin-1")
print("wrote instr_malbolge.c", len(out))
