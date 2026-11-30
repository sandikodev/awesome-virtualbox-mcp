/**
 * Build advisory feedback from a verification report.
 *
 * This module never edits data/servers.json. It only describes corrections a
 * human may review and apply separately.
 */

export function buildFeedback(report, evidenceFile) {
  const suggestions = [];

  if (report.status?.readOnly === false) {
    suggestions.push({
      path: "features.readOnlyMode",
      proposedValue: false,
      reason: "The installed server reported readOnly: false during verification.",
      evidence: "status.readOnly",
    });
  }
  if (report.status?.invokesVBoxManage === true) {
    suggestions.push({
      path: "blindspots[]",
      proposedValue: "Reports VBoxManage invocation; do not describe it as a read-only discovery server.",
      reason: "The installed server reported invokesVBoxManage: true.",
      evidence: "status.invokesVBoxManage",
    });
  }
  if (!report.tools.includes("status")) {
    suggestions.push({
      path: "features.statusTool",
      proposedValue: false,
      reason: "The server did not advertise a status tool.",
      evidence: "tools/list",
    });
  }
  if (report.errors.length > 0) {
    suggestions.push({
      path: "blindspots[]",
      proposedValue: `Verification reported: ${report.errors.join("; ")}`,
      reason: "The post-install smoke test did not pass.",
      evidence: "report.errors",
    });
  }

  return {
    generatedAt: report.verifiedAt,
    server: report.server,
    verdict: report.verdict,
    evidenceFile,
    target: "data/servers.json",
    changesApplied: false,
    suggestions,
    observations: {
      negotiatedProtocol: report.negotiatedProtocol,
      configuredProtocol: report.configuredProtocol,
      tools: report.tools,
      environmentKeys: report.environmentKeys,
      readOnly: report.status?.readOnly ?? null,
      invokesVBoxManage: report.status?.invokesVBoxManage ?? null,
    },
    note: "Advisory only. Promote changes into the curated index after manual review.",
  };
}
