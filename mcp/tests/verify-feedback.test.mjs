import assert from "node:assert/strict";
import test from "node:test";
import { buildFeedback } from "../../scripts/lib/verify-feedback.mjs";

const baseReport = {
  verifiedAt: "2026-11-30T04:10:00.000Z",
  server: "example-mcp",
  verdict: "pass",
  negotiatedProtocol: "2025-11-25",
  configuredProtocol: "auto",
  tools: ["status", "list"],
  environmentKeys: [],
  errors: [],
  status: { readOnly: true, invokesVBoxManage: false },
};

test("a passing verification produces no index suggestions", () => {
  const feedback = buildFeedback(baseReport, "/tmp/verify-example.json");
  assert.equal(feedback.changesApplied, false);
  assert.equal(feedback.target, "data/servers.json");
  assert.deepEqual(feedback.suggestions, []);
  assert.equal(feedback.evidenceFile, "/tmp/verify-example.json");
  assert.equal(feedback.observations.readOnly, true);
});

test("unsafe reports produce advisory corrections without editing the index", () => {
  const feedback = buildFeedback(
    {
      ...baseReport,
      verdict: "fail",
      tools: ["list"],
      errors: ["server does not report readOnly"],
      status: { readOnly: false, invokesVBoxManage: true },
    },
    "/tmp/verify-fail.json",
  );
  assert.equal(feedback.changesApplied, false);
  const paths = feedback.suggestions.map((item) => item.path);
  assert.deepEqual(paths, [
    "features.readOnlyMode",
    "blindspots[]",
    "features.statusTool",
    "blindspots[]",
  ]);
  assert.equal(feedback.suggestions[0].proposedValue, false);
  assert.match(feedback.suggestions[3].proposedValue, /server does not report readOnly/);
});
