/* Local CRT shim: SpiderMonkey/ICU static libs built against MSVC import
   declarations expect __imp__vsnwprintf to exist as a data symbol.
   zig 0.16 mingw target no longer ships a msvcrt import library, so we
   provide the import pointer ourselves and forward to vswprintf. */
#include <stdarg.h>
#include <wchar.h>

static int waa_vsnwprintf_shim(wchar_t *buf, size_t count, const wchar_t *fmt, va_list ap) {
    return vswprintf(buf, count, fmt, ap);
}

void *__imp__vsnwprintf = (void *)waa_vsnwprintf_shim;
