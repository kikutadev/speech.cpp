#include "wav.h"
#include "error.h"
#include <iostream>
#include <string>

int main() {
    // A PCM16 mono stream with the sizes emitted by WavWriter to a pipe.
    const char header[] = "RIFF\xff\xff\xff\xff" "WAVEfmt " "\x10\0\0\0\1\0\1\0" "\x80\x3e\0\0\0\x7d\0\0\2\0\x10\0" "data\xff\xff\xff\xff";
    std::string bytes(header, sizeof(header) - 1);
    bytes.append("\0\x40\0\xc0", 4);
    const auto check = [](const std::string & input) {
        const Wav wav = parse_wav(input, "captured stream");
        return wav.sample_rate == 16000 && wav.channels == 1 && wav.samples == std::vector<float>{0.5f, -0.5f};
    };
    try {
        if (!check(bytes)) return 1;
        std::string regular = bytes;
        regular.replace(4, 4, "\x28\0\0\0", 4);
        regular.replace(40, 4, "\4\0\0\0", 4);
        if (!check(regular)) return 1;
        regular.pop_back();
        try {
            parse_wav(regular, "truncated WAVE");
            return 1;
        } catch (const Error & e) {
            if (e.fault() != Fault::File) return 1;
        }
    } catch (const Error & e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
    return 0;
}
