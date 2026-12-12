import { resolveServer, type Landscape, type ServerEntry } from "./landscape.js";
import { normalizeClientName, normalizeOsFamily } from "./steering.js";

export type LabScenario =
  | "personal_lab"
  | "gns3_lab"
  | "headless_lab"
  | "gui_desktop"
  | "iso_install"
  | "forensics_lab"
  | "disk_resize"
  | "multi_hypervisor";

export type DisplayMode = "headless" | "gui" | "hybrid";

export type SupportedClient =
  | "opencode"
  | "antigravity"
  | "claude-code"
  | "claude-desktop"
  | "cursor"
  | "vscode"
  | "gemini-cli"
  | "pi"
  | "codex";

export interface MapCapabilitiesOptions {
  scenario: LabScenario;
  displayMode?: DisplayMode;
  hostOs?: string;
  client?: string;
  readOnlyRequired?: boolean;
  allowVboxwebsrv?: boolean;
}

interface CapabilityRequirement {
  capability: string;
  featureKey: string;
  required: boolean;
  notes: string;
}

const SCENARIO_REQUIREMENTS: Record<LabScenario, CapabilityRequirement[]> = {
  personal_lab: [
    { capability: "VM Lifecycle (start headless/GUI, stop, clone)", featureKey: "lifecycle", required: true, notes: "Core VM creation and power management" },
    { capability: "Snapshots & State Rollback", featureKey: "snapshot", required: true, notes: "Fast rollback between lab experiments" },
    { capability: "Virtual Networking (NAT, Host-Only, Internal)", featureKey: "network", required: true, notes: "Isolate or bridge personal lab VMs" },
    { capability: "Guest Command Execution / SSH / WinRM", featureKey: "guestExec", required: true, notes: "Automate guest provisioning without GUI clicks" },
    { capability: "Screenshot & Display Inspection", featureKey: "screen", required: false, notes: "Helpful in hybrid/GUI troubleshooting" },
  ],
  gns3_lab: [
    { capability: "Serial Console (Router / Switch / Appliance TTY)", featureKey: "serial", required: true, notes: "Essential for headless network appliances and GNS3 console pipes" },
    { capability: "Virtual Networking (Host-Only / Internal / Bridged)", featureKey: "network", required: true, notes: "Wire GNS3 topologies across VirtualBox adapters" },
    { capability: "Headless VM Lifecycle", featureKey: "lifecycle", required: true, notes: "Start/stop GNS3 VirtualBox nodes cleanly" },
    { capability: "Snapshots & Topology Checkpoints", featureKey: "snapshot", required: true, notes: "Checkpoint lab topologies before routing changes" },
    { capability: "Packet Capture & Memory Forensics (companion)", featureKey: "forensics", required: false, notes: "Capture traffic/PCAPs on lab links" },
  ],
  headless_lab: [
    { capability: "Headless VM Lifecycle (VBoxHeadless / VRDP)", featureKey: "lifecycle", required: true, notes: "Manage VMs with zero host desktop dependency" },
    { capability: "Guest Exec + SSH / WinRM Channel", featureKey: "guestExec", required: true, notes: "Operate guests purely over terminal channels" },
    { capability: "Snapshots & Rollback", featureKey: "snapshot", required: true, notes: "Safe pre-change checkpoints" },
    { capability: "Virtual Networking", featureKey: "network", required: true, notes: "Port-forwarding and host-only lab access" },
  ],
  gui_desktop: [
    { capability: "Screenshot Capture", featureKey: "screen", required: true, notes: "Visual state feedback for GUI agents" },
    { capability: "Mouse Pointer & Click Control", featureKey: "mouse", required: true, notes: "Interact with desktop dialogs (USB tablet recommended)" },
    { capability: "Keyboard Input & Scancodes", featureKey: "keyboard", required: true, notes: "Type text and send boot/hotkey sequences" },
    { capability: "VM Lifecycle & Snapshots", featureKey: "lifecycle", required: true, notes: "Boot and restore desktop states" },
  ],
  iso_install: [
    { capability: "Screenshot Capture", featureKey: "screen", required: true, notes: "Read installer screens in a vision loop" },
    { capability: "Mouse & Keyboard / Boot Scancodes", featureKey: "keyboard", required: true, notes: "Navigate BIOS/UEFI boot prompts and OS installers" },
    { capability: "Mouse Control", featureKey: "mouse", required: true, notes: "Click installer steps" },
    { capability: "VM Lifecycle & Storage", featureKey: "lifecycle", required: true, notes: "Attach ISO and manage VM reboots" },
  ],
  forensics_lab: [
    { capability: "PCAP & Memory Dump Forensics", featureKey: "forensics", required: true, notes: "Non-destructive evidence acquisition" },
    { capability: "Tool Safety Annotations & Credential Redaction", featureKey: "toolAnnotations", required: true, notes: "Prevent accidental mutation or secret leakage" },
    { capability: "Snapshots & Read-Only Inspection", featureKey: "snapshot", required: true, notes: "Preserve forensic evidence state" },
    { capability: "Virtual Networking", featureKey: "network", required: false, notes: "Isolate malware/lab networks" },
  ],
  disk_resize: [
    { capability: "Guest Command Execution", featureKey: "guestExec", required: true, notes: "Inspect and extend guest partitions/filesystems" },
    { capability: "SSH / WinRM Channel", featureKey: "winrm", required: true, notes: "Execute resize without leaking credentials in guestcontrol args" },
    { capability: "Snapshots & Lifecycle", featureKey: "snapshot", required: true, notes: "Check snapshot state before VHD/VDI resize" },
  ],
  multi_hypervisor: [
    { capability: "Multi-Hypervisor Abstraction", featureKey: "multiHypervisor", required: true, notes: "Manage VirtualBox alongside VMware/Hyper-V/KVM/Proxmox/Docker" },
    { capability: "VM Lifecycle & Snapshots", featureKey: "lifecycle", required: true, notes: "Unified start/stop/snapshot across backends" },
    { capability: "Virtual Networking", featureKey: "network", required: true, notes: "Cross-hypervisor lab networking" },
  ],
};

function compatibleWithHostAndClient(
  server: ServerEntry,
  hostOs?: string,
  client?: string,
  readOnlyRequired = false,
  allowVboxwebsrv = false,
): { ok: boolean; reasons: string[] } {
  const reasons: string[] = [];
  if (hostOs) {
    const wantedOs = normalizeOsFamily(hostOs);
    const supportsOs = (server.os ?? []).some((os) => normalizeOsFamily(os) === wantedOs);
    if (!supportsOs) reasons.push(`Host OS ${hostOs} not supported`);
  }
  if (client) {
    const wantedClient = normalizeClientName(client);
    const clients = (server.clients ?? []).map(normalizeClientName);
    if (!clients.includes(wantedClient) && !clients.includes("any-mcp-client")) {
      reasons.push(`Client ${client} not listed`);
    }
  }
  if (readOnlyRequired && !server.features.readOnlyMode && !server.features.toolAnnotations) {
    reasons.push("Lacks readOnlyMode or toolAnnotations");
  }
  if (!allowVboxwebsrv) {
    const text = `${server.description} ${server.blindspots.join(" ")}`.toLowerCase();
    if (text.includes("vboxwebsrv")) {
      reasons.push("Uses vboxwebsrv (disallowed by policy)");
    }
  }
  return { ok: reasons.length === 0, reasons };
}

function serverScoreForReqs(server: ServerEntry, reqs: CapabilityRequirement[], displayMode: DisplayMode): number {
  let score = 0;
  for (const req of reqs) {
    const has =
      req.featureKey === "winrm"
        ? Boolean(server.features.winrm || server.features.ssh)
        : Boolean(server.features[req.featureKey]);
    if (has) {
      score += req.required ? 25 : 10;
    }
  }
  if (displayMode === "gui" && server.features.screen && server.features.mouse && server.features.keyboard) {
    score += 12;
  }
  if (displayMode === "headless" && (server.features.ssh || server.features.winrm || server.features.serial)) {
    score += 8;
  }
  if (server.features.readOnlyMode) score += 5;
  if (server.features.toolAnnotations) score += 5;
  const text = `${server.description} ${server.blindspots.join(" ")}`.toLowerCase();
  const hasE2e = text.includes("e2e") && !text.includes("no public ci/e2e") && !text.includes("no ci/e2e") && !text.includes("no e2e");
  if (hasE2e) score += 10;
  score += Math.min(8, Math.round((server.commits90d ?? 0) / 15));
  score += Math.min(4, server.stars ?? 0);
  return score;
}

export function mapLabCapabilities(landscape: Landscape, options: MapCapabilitiesOptions) {
  const displayMode: DisplayMode =
    options.displayMode ??
    (options.scenario === "gui_desktop" || options.scenario === "iso_install"
      ? "gui"
      : options.scenario === "gns3_lab" || options.scenario === "headless_lab"
        ? "headless"
        : "hybrid");

  const reqs = SCENARIO_REQUIREMENTS[options.scenario];
  const evaluated = landscape.servers.map((server) => {
    const compat = compatibleWithHostAndClient(
      server,
      options.hostOs,
      options.client,
      options.readOnlyRequired ?? false,
      options.allowVboxwebsrv ?? false,
    );
    const score = compat.ok ? serverScoreForReqs(server, reqs, displayMode) : -1;
    return { server, compat, score };
  });

  const eligible = evaluated.filter((item) => item.compat.ok).sort((a, b) => b.score - a.score);
  const primary = eligible[0]?.server ?? null;

  const capabilityMap = reqs.map((req) => {
    const providers = eligible
      .filter((item) =>
        req.featureKey === "winrm"
          ? item.server.features.winrm || item.server.features.ssh
          : Boolean(item.server.features[req.featureKey]),
      )
      .map((item) => ({
        id: item.server.id,
        repo: item.server.repo,
        toolCount: item.server.toolCount,
        runtime: item.server.runtime ?? "unknown",
      }));
    const coveredByPrimary = primary
      ? req.featureKey === "winrm"
        ? Boolean(primary.features.winrm || primary.features.ssh)
        : Boolean(primary.features[req.featureKey])
      : false;
    return {
      capability: req.capability,
      featureKey: req.featureKey,
      required: req.required,
      notes: req.notes,
      coveredByPrimary,
      bestProvider: providers[0] ?? null,
      alternatives: providers.slice(1, 3),
    };
  });

  const stackSet = new Map<string, { server: ServerEntry; role: string }>();
  if (primary) {
    stackSet.set(primary.repo, {
      server: primary,
      role: `Primary ${options.scenario} (${displayMode}) controller`,
    });
  }
  for (const row of capabilityMap) {
    if (!row.coveredByPrimary && row.bestProvider) {
      const candidate = landscape.servers.find((s) => s.repo === row.bestProvider!.repo);
      if (candidate && !stackSet.has(candidate.repo)) {
        stackSet.set(candidate.repo, {
          server: candidate,
          role: `Companion for ${row.capability}`,
        });
      }
    }
  }

  // If Linux GUI boot scancodes are relevant in hybrid/iso_install, suggest fajaryoedha as companion if eligible
  if (
    (options.scenario === "iso_install" || options.scenario === "gui_desktop") &&
    (!options.hostOs || normalizeOsFamily(options.hostOs) === "linux")
  ) {
    const bootHelper = eligible.find((e) => e.server.id.includes("fajaryoedha"));
    if (bootHelper && !stackSet.has(bootHelper.server.repo)) {
      stackSet.set(bootHelper.server.repo, {
        server: bootHelper.server,
        role: "Optional boot-screen scancode & crop/zoom companion (Linux XPCOM)",
      });
    }
  }

  const recommendedStack = [...stackSet.values()].map((entry) => ({
    id: entry.server.id,
    repo: entry.server.repo,
    role: entry.role,
    runtime: entry.server.runtime ?? "unknown",
    toolCount: entry.server.toolCount,
    blindspots: entry.server.blindspots,
  }));

  const warnings: string[] = [];
  if (displayMode === "headless" && options.scenario === "gns3_lab") {
    warnings.push(
      "GNS3 topologies run VirtualBox nodes headless with serial pipes and host-only/internal adapters; verify VBoxManage network/serial permissions before running.",
    );
  }
  for (const item of recommendedStack) {
    if ((item.toolCount ?? 0) > 40) {
      warnings.push(
        `${item.repo} exposes ${item.toolCount} tools; enable lazy/deferred tool loading or codemode in your MCP client.`,
      );
    }
  }
  if (!primary) {
    warnings.push("No single candidate matched all strict filters; relax readOnlyRequired/allowVboxwebsrv or inspect rejected reasons.");
  }

  const lines = [
    `Capability map for "${options.scenario}" (displayMode=${displayMode}${options.hostOs ? `, hostOs=${options.hostOs}` : ""}${options.client ? `, client=${options.client}` : ""}):`,
    "",
    ...capabilityMap.map(
      (row) =>
        `- [${row.required ? "REQUIRED" : "OPTIONAL"}] ${row.capability}: ${
          row.bestProvider ? `${row.bestProvider.repo}${row.coveredByPrimary ? " (primary)" : " (companion)"}` : "UNCOVERED"
        }`,
    ),
    "",
    `Recommended stack (${recommendedStack.length} repo${recommendedStack.length === 1 ? "" : "s"}):`,
    ...recommendedStack.map((item, idx) => `${idx + 1}. ${item.repo} — ${item.role}`),
    ...(warnings.length ? ["", "Warnings:", ...warnings.map((w) => `- ${w}`)] : []),
  ];

  return {
    text: lines.join("\n"),
    structured: {
      generatedAt: landscape.generatedAt,
      scenario: options.scenario,
      displayMode,
      hostOs: options.hostOs ?? null,
      client: options.client ?? null,
      primaryServer: primary ? primary.repo : null,
      capabilityMap,
      recommendedStack,
      warnings,
      excludedCount: evaluated.length - eligible.length,
      provisionCommand: recommendedStack.length
        ? `python3 scripts/provision_mcp.py plan-stack --repos ${recommendedStack.map((s) => s.repo).join(",")} --client ${normalizeClientName(options.client ?? "antigravity")}`
        : null,
    },
  };
}

export interface PlanProvisioningOptions {
  repos: string[];
  client?: SupportedClient;
  installDir?: string;
}

function detectRuntimeFromServer(server: ServerEntry): "node" | "python" | "go" | "unknown" {
  const lang = (server.language ?? "").toLowerCase();
  if (lang === "typescript" || lang === "javascript") return "node";
  if (lang === "python") return "python";
  if (lang === "go") return "go";
  return "unknown";
}

function buildClientSnippet(
  client: SupportedClient,
  serverName: string,
  command: string[],
  env: Record<string, string>,
): { configKey: string; snippet: unknown } {
  const [bin, ...args] = command;
  if (client === "opencode") {
    return {
      configKey: "mcp.servers",
      snippet: {
        mcp: {
          servers: {
            [serverName]: {
              type: "local",
              command,
              environment: env,
              protocol: "auto",
            },
          },
        },
      },
    };
  }
  if (client === "vscode") {
    return {
      configKey: "servers",
      snippet: {
        servers: {
          [serverName]: {
            type: "stdio",
            command: bin,
            args,
            ...(Object.keys(env).length ? { env } : {}),
          },
        },
      },
    };
  }
  if (client === "codex") {
    return {
      configKey: `mcp_servers.${serverName}`,
      snippet: `[mcp_servers.${serverName}]\ncommand = ${JSON.stringify(bin)}\nargs = ${JSON.stringify(args)}`,
    };
  }
  // antigravity, claude-code, claude-desktop, cursor, gemini-cli, pi
  return {
    configKey: "mcpServers",
    snippet: {
      mcpServers: {
        [serverName]: {
          command: bin,
          args,
          ...(Object.keys(env).length ? { env } : {}),
        },
      },
    },
  };
}

export function planProvisioning(landscape: Landscape, options: PlanProvisioningOptions) {
  const client: SupportedClient = options.client ?? "antigravity";
  const baseDir = options.installDir ?? "/tmp/awesome-vbox/servers";

  const entries = options.repos.map((ref) => {
    const server = resolveServer(landscape, ref);
    const runtime = detectRuntimeFromServer(server);
    const slug = server.repo.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    const targetDir = `${baseDir}/${slug}`;

    let command: string[];
    let installSteps: string[];
    if (runtime === "node") {
      command = ["node", `${targetDir}/dist/index.js`];
      installSteps = [
        `git clone https://github.com/${server.repo}.git ${targetDir}`,
        `npm install --prefix ${targetDir}`,
        `npm run build --prefix ${targetDir}`,
      ];
    } else if (runtime === "go") {
      const binName = server.repo.split("/")[1] ?? slug;
      command = [`${targetDir}/${binName}`];
      installSteps = [
        `git clone https://github.com/${server.repo}.git ${targetDir}`,
        `go build -C ${targetDir} -o ${targetDir}/${binName} .`,
      ];
    } else if (runtime === "python") {
      command = ["uv", "run", "--directory", targetDir, "python", "-m", "<confirm-entrypoint>"];
      installSteps = [
        `git clone https://github.com/${server.repo}.git ${targetDir}`,
        `uv sync --directory ${targetDir}`,
      ];
    } else {
      command = ["<confirm-entrypoint>"];
      installSteps = [`git clone https://github.com/${server.repo}.git ${targetDir}`];
    }

    const env: Record<string, string> = {};
    if (server.features.readOnlyMode) {
      env.VBOX_READONLY = "1";
    }

    const clientConfig = buildClientSnippet(client, server.id, command, env);
    const cliCommands = [
      `python3 scripts/provision_mcp.py plan --repo ${server.repo} --client ${client} --install-dir ${baseDir}`,
      `python3 scripts/provision_mcp.py approve --plan <plan-file> --approve <plan-id>`,
      `python3 scripts/provision_mcp.py apply --plan <plan-file> --approve <plan-id>`,
      `node scripts/verify_install.mjs ${server.id} --client ${client} --allow-mutating`,
    ];

    return {
      id: server.id,
      repo: server.repo,
      runtime,
      license: server.license ?? "unknown",
      toolCount: server.toolCount,
      installDir: targetDir,
      installSteps,
      client,
      clientConfig,
      cliCommands,
      blindspots: server.blindspots,
      readOnlyDefaultHint: server.features.readOnlyMode ? "VBOX_READONLY=1 pre-set in preview; remove only when mutating operations are approved." : null,
    };
  });

  const stackCommand = `python3 scripts/provision_mcp.py plan-stack --repos ${entries.map((e) => e.repo).join(",")} --client ${client} --install-dir ${baseDir}`;

  const text = [
    `Read-only provisioning plan for client "${client}" (${entries.length} server${entries.length === 1 ? "" : "s"}):`,
    "No files were modified and nothing was installed. Use scripts/provision_mcp.py with explicit approval to execute.",
    "",
    ...entries.flatMap((entry, index) => [
      `${index + 1}. ${entry.repo} (runtime: ${entry.runtime}, license: ${entry.license})`,
      `   Install dir: ${entry.installDir}`,
      `   Plan command: ${entry.cliCommands[0]}`,
      ...(entry.blindspots.length ? [`   Blind spots: ${entry.blindspots[0]}`] : []),
      "",
    ]),
    `Batch stack command: ${stackCommand}`,
  ].join("\n");

  return {
    text,
    structured: {
      generatedAt: landscape.generatedAt,
      readOnly: true,
      executed: false,
      client,
      stackCommand,
      plans: entries,
    },
  };
}
