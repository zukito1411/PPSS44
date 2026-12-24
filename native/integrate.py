"""Add PPSS44's handheld policy to the public shadPS4/FEX source before compilation."""
from pathlib import Path
import shutil
import sys

root = Path(sys.argv[1]) / "src"
shutil.copyfile(Path(__file__).with_name("handheld.h"), root / "ppss44_handheld.h")

def patch(path, before, after):
    p = root / path
    source = p.read_text()
    if source.count(before) != 1:
        raise ValueError(f"Unexpected source in {p} for {before}")
    p.write_text(source.replace(before, after))

patch("main.cpp", "int main(int argc, char* argv[]) {", '''#include "ppss44_handheld.h"
int main(int argc, char* argv[]) {
    PPSS44::Start();''')

swap = "video_core/renderer_vulkan/vk_swapchain.cpp"
patch(swap, "#include <algorithm>", '#include <algorithm>\n#include "ppss44_handheld.h"')
patch(swap, "    const auto requested_mode = EmulatorSettings.GetPresentMode();", '''
    const auto configured = EmulatorSettings.GetPresentMode();
    const auto requested_mode = PPSS44::Timing(instance.GetVendorID(),
        PPSS44::Env("PPSS44_GPU_FAMILY"), configured);
    std::fprintf(stderr, "PPSS44 Vulkan vendor=%x timing=%.*s\\n", instance.GetVendorID(),
                 int(requested_mode.size()), requested_mode.data());''')
patch(swap, """    image_count = capabilities.minImageCount + 1;
    if (capabilities.maxImageCount > 0) {
        image_count = std::min(image_count, capabilities.maxImageCount);
    }""", """    image_count = PPSS44::ImageCount(capabilities.minImageCount, capabilities.maxImageCount,
                                      PPSS44::Env("PPSS44_GPU_QUEUE") == "1");""")

# The embedded FEXCore does not run the desktop FEX launcher. Populate its config directly.
fex = "core/fex/fex_guest_engine.cpp"
patch(fex, '#include "fex_guest_engine.h"', '#include "fex_guest_engine.h"\n#include <string_view>')
anchor = '      FEXCore::Config::Set(FEXCore::Config::CONFIG_DISABLETELEMETRY, "1");'
lines = [anchor]
for key in ["TSOENABLED", "VECTORTSOENABLED", "HALFBARRIERTSOENABLED",
            "STRICTINPROCESSSPLITLOCKS", "MULTIBLOCK", "DYNAMICL1CACHE"]:
    lines.append(f'''      if (auto* value = std::getenv("FEX_{key}"); value &&
          (std::string_view(value) == "1" || std::string_view(value) == "0")) {{
          FEXCore::Config::Set(FEXCore::Config::CONFIG_{key}, value);
      }}''')
lines.append('''      if (auto* value = std::getenv("FEX_MAXINST")) {
          char* end = nullptr;
          const long count = std::strtol(value, &end, 10);
          if (count >= 1 && count <= 10000 && end && !*end)
              FEXCore::Config::Set(FEXCore::Config::CONFIG_MAXINST, value);
      }
      if (auto* value = std::getenv("FEX_SMCCHECKS")) {
          FEXCore::Config::Set(FEXCore::Config::CONFIG_SMCCHECKS,
              std::string_view(value) == "none" ? "0" : "1");
      }''')
patch(fex, anchor, "\n".join(lines))
