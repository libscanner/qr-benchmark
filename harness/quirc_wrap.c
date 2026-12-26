/* quirc for the benchmark (harness/run_reader.py): one call per greyscale image.
 *
 *   int qw_decode(const unsigned char *gray, int w, int h, unsigned char *out, int cap);
 *
 * Input: w x h bytes, row by row. Every decoded code goes to out as [length: 4 bytes LE][payload bytes];
 * the number of codes is returned (-1 if quirc has no memory). A code with an ECC error is retried mirrored
 * (quirc_flip), as the quirc README advises.
 *
 * Build (quirc sources: github.com/dlbeer/quirc, ISC licence):
 *   gcc -O2 -shared -o quirc_wrap.dll harness/quirc_wrap.c <quirc>/lib/*.c -I<quirc>/lib
 */
#include <string.h>

#include "quirc.h"

#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

EXPORT int qw_decode(const unsigned char *gray, int w, int h, unsigned char *out, int cap)
{
    struct quirc *q = quirc_new();
    if (!q)
        return -1;
    if (quirc_resize(q, w, h) < 0) {
        quirc_destroy(q);
        return -1;
    }
    int qw = 0, qh = 0;
    unsigned char *buf = quirc_begin(q, &qw, &qh);
    memcpy(buf, gray, (size_t)w * (size_t)h);
    quirc_end(q);

    int n = quirc_count(q), found = 0, pos = 0;
    for (int i = 0; i < n; i++) {
        struct quirc_code code;
        struct quirc_data data;
        quirc_extract(q, i, &code);
        quirc_decode_error_t err = quirc_decode(&code, &data);
        if (err == QUIRC_ERROR_DATA_ECC) {
            quirc_flip(&code);
            err = quirc_decode(&code, &data);
        }
        if (err)
            continue;
        int len = data.payload_len;
        if (pos + 4 + len > cap)
            break;
        out[pos] = (unsigned char)(len & 0xff);
        out[pos + 1] = (unsigned char)((len >> 8) & 0xff);
        out[pos + 2] = (unsigned char)((len >> 16) & 0xff);
        out[pos + 3] = (unsigned char)((len >> 24) & 0xff);
        memcpy(out + pos + 4, data.payload, (size_t)len);
        pos += 4 + len;
        found++;
    }
    quirc_destroy(q);
    return found;
}
