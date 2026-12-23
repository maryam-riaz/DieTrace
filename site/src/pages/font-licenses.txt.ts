import { readFileSync } from "node:fs";
import { join } from "node:path";

export function GET() {
  const fonts = ["barlow", "barlow-semi-condensed", "ibm-plex-mono"];
  return new Response(
    fonts
      .map((font) =>
        readFileSync(
          join("node_modules", "@fontsource", font, "LICENSE"),
          "utf8",
        ),
      )
      .join("\n\n"),
    {
      headers: { "Content-Type": "text/plain; charset=utf-8" },
    },
  );
}
