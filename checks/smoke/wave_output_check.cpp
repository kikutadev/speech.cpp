 // Standalone macOS regression (funopen); see the PR for the compile command.

// Check WAVE sizes and PCM, and propagation of a transient buffered write failure.
#include "wave-output.h"
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <stdexcept>
#include <string>

static void require(bool ok, const char *message) {
    if (!ok) throw std::runtime_error(message);
}

// Stand-ins for the two library symbols used by wave-output.cpp.
extern "C" const char *speech_status_name(speech_status status) {
    return status == SPEECH_ERROR_IO ? "io" : "unexpected";
}
extern "C" FILE *ggml_fopen(const char *path, const char *mode) {
    return std::fopen(path, mode);
}

static void regular() {
    FILE *f = std::tmpfile();
    require(f != nullptr, "tmpfile");
    WavWriter w(f, 16000);
    const float samples[] = {0, 1, -1};
    w.write(samples, 2);
    w.write(samples + 2, 1);
    w.finish();
    require(std::fseek(f, 0, SEEK_SET) == 0, "seek");
    unsigned char b[50];
    require(std::fread(b, 1, sizeof b, f) == sizeof b, "length");
    require(std::fgetc(f) == EOF, "extra bytes");
    require(std::memcmp(b, "RIFF", 4) == 0 && b[4] == 42 && b[5] == 0 && b[6] == 0 && b[7] == 0 &&
            std::memcmp(b + 8, "WAVEfmt ", 8) == 0 &&
            std::memcmp(b + 36, "data", 4) == 0 && b[40] == 6 && b[41] == 0 && b[42] == 0 && b[43] == 0 &&
            b[44] == 0 && b[45] == 0 && b[46] == 255 && b[47] == 127 &&
            b[48] == 1 && b[49] == 128, "header or PCM");
    std::fclose(f);
}

struct Sink {
    bool fail = false;
    int failures = 0;
    std::string bytes;
};
static int put(void *p, const char *b, int n) {
    auto &s = *static_cast<Sink *>(p);
    if (s.fail) {
        s.fail = false;
        ++s.failures;
        errno = EIO;
        return -1;
    }
    s.bytes.append(b, n);
    return n;
}
static void transient() {
    Sink s;
    FILE *f = funopen(&s, nullptr, put, nullptr, nullptr);
    require(f != nullptr, "funopen");
    char buffer[4096];
    require(setvbuf(f, buffer, _IOFBF, sizeof buffer) == 0, "setvbuf");
    WavWriter w(f, 16000);
    const float sample = 0.5f;
    w.write(&sample, 1);
    require(s.bytes.size() == 46, "first write");
    s.fail = true;
    bool rejected = false;
    try {
        w.write(&sample, 1);
    } catch (const Failure &e) {
        rejected = e.code() == "io" && e.option().empty();
    }
    require(s.failures == 1, "injection did not fire");
    if (!rejected) {
        w.finish();
        std::fprintf(stderr, "write and finish succeeded despite EIO; bytes=%zu\n", s.bytes.size());
    }
    std::fclose(f);
    require(rejected, "write must report IO failure");
}
int main() {
    try {
        regular();
        std::puts("regular: pass");
        transient();
        std::puts("transient: pass");
        return 0;
    } catch (const std::exception &e) {
        std::fprintf(stderr, "%s\n", e.what());
        return 1;
    }
}
