import data from "../measurements.json";
export function GET() {
  return Response.json({
    units: {
      sizes: "Working set, bytes",
      cycles: "Median of per-run minimum cycles per load at each size",
      caches: "Capacity in bytes. Match means within one sweep step.",
      period: "Median learned pattern length in branches",
      penalty: "Median misprediction penalty in cycles",
      spacing:
        "T480 Windows, E4 run 20261203_0331. Keys are byte strides. Minimum cycles per load for 1 to 16 addresses.",
      split:
        "T480 Windows, E3 run 20261203_0331. Minimum cycles per load for byte offsets 0 to 252 in steps of 4.",
    },
    ...data,
  });
}
