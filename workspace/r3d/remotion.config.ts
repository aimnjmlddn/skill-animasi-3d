import { Config } from "@remotion/cli/config";
import fs from "fs";

// Cloud container (Linux, no GPU): Playwright's headless shell + software GL.
// Windows / macOS PC: Remotion's own browser + ANGLE, which uses the GPU (GTX 1650 on the user's PC).
const shell = "/opt/pw-browsers/chromium_headless_shell";
if (process.platform === "linux" && fs.existsSync(shell)) {
  Config.setBrowserExecutable(shell);
  Config.setChromiumOpenGlRenderer("swangle");
} else {
  Config.setChromiumOpenGlRenderer("angle");
}
