#include "../native/handheld.h"
#include <cassert>
int main() {
    using namespace PPSS44;
    assert(Timing(0x5143, "auto", "Fifo") == "Mailbox");
    assert(Timing(0x13B5, "auto", "Mailbox") == "Fifo");
    assert(Timing(0x5143, "mali", "Immediate") == "Immediate");
    assert(Timing(0x13B5, "adreno", "Immediate") == "Immediate");
    assert(Timing(0x5143, "off", "Fifo") == "Fifo");
    assert(Timing(0, "auto", "Immediate") == "Immediate");
    assert(ImageCount(2, 3, true) == 3);
    assert(ImageCount(2, 0, true) == 4);
    assert(ImageCount(2, 0, false) == 3);
    assert(Budget(8) == 6 && Budget(3) == 3);
    setenv("PPSS44_CPU","all",1);
    Start();
    setenv("PPSS44_CPU","balanced",1);
    Start();
    std::puts("PASS: native CPU budget, GPU vendor detection and graphics buffer limits");
}
