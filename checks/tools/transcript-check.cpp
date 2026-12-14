// Checks transcript joins, word timestamps and stable text without loading a model.
// usage: transcript-check
#include "transcript.h"
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>
#include <cmath>
#include <iostream>
int main() {
    Transcript whole, part;
    part.text = "hello";
    part.tokens = {{0.1, 0.4, "hello", -1}};
    append_part(whole, part, 1.0);
    part.text = "world";
    part.tokens = {{0.0, 0.5, "world", -1}};
    append_part(whole, part, 2.0);
    assert(whole.text == "hello world");
    assert(whole.tokens.size() == 2);
    assert(std::abs(whole.tokens[0].start - 1.1) < 1e-8);
    assert(std::abs(whole.tokens[1].end - 2.5) < 1e-8);
    assert(whole.tokens[1].text == " world");
    append_part(whole, Transcript{}, 3.0);
    assert(whole.text == "hello world");
    std::cout << "append_part English, empty and offsets passed\n";
    assert(agreed_beginning("hello world", "hello there") == "hello ");
    assert(agreed_beginning("今日は晴れ", "今日は雨") == "今日は");
    assert(agreed_beginning("", "hello").empty());
    assert(agreed_beginning("hello wor", "hello world") == "hello ");
    assert(agreed_beginning("hello world", "hello world") == "hello ");
    Transcript ja, j;
    j.text = "今日は"; append_part(ja, j, 0);
    j.text = "晴れ"; append_part(ja, j, 1);
    assert(ja.text == "今日は晴れ");
    auto words = words_of({{0, 0.2, "hel", -1}, {0.2, 0.4, "lo", -1}, {0.4, 0.7, " world", -1}, {0.7, 0.8, "", -1}, {0.8, 1, "日", -1}, {1, 1.2, "本", -1}});
    assert(words.size() == 4 && words[0].text == "hello" && words[0].end == 0.4);
    assert(words[1].text == "world" && words[1].end == 0.7);
    assert(words[2].text == "日" && words[3].text == "本");
    assert(words_of({}).empty());
    assert(words_of({{0, 1, " ", -1}, {1, 2, "", -1}}).empty());
    Transcript first, second;
    first.text = "hello"; first.tokens = {{0, 0.5, "hello", -1}};
    second.text = "world"; second.tokens = {{0, 0.1, "", -1}, {0.1, 0.2, "", -1}, {0.2, 0.5, "world", -1}};
    append_part(first, second, 2);
    auto joined = words_of(first.tokens);
    std::cerr << "joined second word starts at " << joined.at(1).start << " (expected 2.2)" << std::endl;
    assert(joined.size() == 2 && joined[1].text == "world");
    assert(std::abs(joined[1].start - 2.2) < 1e-8);
    assert(first.tokens[1].text.empty());
    assert(first.tokens[2].text.empty());
    assert(first.tokens[3].text == " world");
    assert(joined[1].end == 2.5);
    Transcript timed, untimed;
    timed.text = "hello"; timed.segments = {{0, 1, "hello", 4}};
    timed.languages = {"en"};
    Transcript next;
    next.text = "world"; next.segments = {{0, 1, "", -1}, {1, 2, "world", 5}};
    next.languages = {"en", "ja"}; next.stop = SPEECH_STOP_MODEL_LIMIT;
    append_part(timed, next, 3);
    assert(timed.segments[1].text.empty());
    assert(timed.segments[2].text == " world" && timed.segments[2].start == 4 && timed.segments[2].speaker == 5);
    assert((timed.languages == std::vector<std::string>{"en", "ja"}));
    assert(timed.stop == SPEECH_STOP_MODEL_LIMIT);
    untimed.text = "again"; untimed.untimed = "no times";
    append_part(timed, untimed, 5);
    assert(timed.segments.empty() && timed.tokens.empty() && timed.untimed == untimed.untimed);
    std::cout << "words and Japanese join passed\n";
    std::cout << "agreed_beginning English: [" << agreed_beginning("hello world", "hello there") << "]\n";
    std::cout << "agreed_beginning Japanese: [" << agreed_beginning("今日は晴れ", "今日は雨") << "]\n";
    std::cout << "agreed_beginning empty: [" << agreed_beginning("", "hello") << "]\n";
}
