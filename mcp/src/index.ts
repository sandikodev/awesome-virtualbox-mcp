#!/usr/bin/env node
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import {
  compareServers,
  getBlindspots,
  listServers,
  loadLandscape,
  status,
} from "./landscape.js";
import {
  assessEnvironment,
  loadSteering,
  ProfileInputSchema,
  recommendWithSteering,
} from "./steering.js";
import { decorateWithRemoteDecision } from "./decision-adapter.js";

function result(text: string, structuredContent: Record<string, unknown>) {
  return {
    content: [{ type: "text" as const, text }],
    structuredContent,
  };
}

const readOnlyAnnotations = {
  readOnlyHint: true,
  destructiveHint: false,
  idempotentHint: true,
  openWorldHint: false,
};

async function main(): Promise<void> {
  const landscape = await loadLandscape();
  const steering = await loadSteering();

  const server = new McpServer(
    { name: "awesome-virtualbox-mcp", version: "1.0.0" },
    { capabilities: { tools: {} } },
  );

  server.registerTool(
    "list_virtualbox_mcp_servers",
    {
      title: "List VirtualBox MCP servers",
      description:
        "List community VirtualBox MCP servers with activity metrics, key features, and who each is best for. Only reads the local index.",
      annotations: readOnlyAnnotations,
      inputSchema: {
        format: z.enum(["text", "json"]).default("text").describe("Return text or JSON output."),
        limit: z.number().int().min(1).max(50).default(20).describe("Maximum number of servers."),
        need: z.string().optional().describe("Keyword filter, for example 'serial' or 'forensics'."),
      },
    },
    async (args) => {
      const output = listServers(landscape, args);
      return result(output.text, output.structured as Record<string, unknown>);
    },
  );

  server.registerTool(
    "compare_servers",
    {
      title: "Compare VirtualBox MCP servers",
      description:
        "Compare two to five servers by metrics, runtime, client support, and a feature matrix.",
      annotations: readOnlyAnnotations,
      inputSchema: {
        servers: z
          .array(z.string().min(1))
          .min(2)
          .max(5)
          .describe("Server id, repo, or name to compare."),
        dimensions: z
          .array(z.string().min(1))
          .optional()
          .describe("Specific dimensions; leave empty for the full matrix."),
      },
    },
    async (args) => {
      const output = compareServers(landscape, args);
      return result(output.text, output.structured as Record<string, unknown>);
    },
  );

  server.registerTool(
    "get_blindspots",
    {
      title: "VirtualBox MCP server blind spots",
      description:
        "Get cross-ecosystem blind spots or blind spots for a specific server, including opportunities to contribute.",
      annotations: readOnlyAnnotations,
      inputSchema: {
        server: z.string().optional().describe("Server id, repo, or name; leave empty for all servers."),
      },
    },
    async (args) => {
      const output = getBlindspots(landscape, args);
      return result(output.text, output.structured as Record<string, unknown>);
    },
  );

  server.registerTool(
    "assess_environment",
    {
      title: "Assess the user environment before recommending",
      description:
        "Validate the user's host, guest, workflow, client, safety, and constraint profile. Returns a JEV/Laya-shaped route: needs_input, review, or auto. Never infers missing values.",
      annotations: readOnlyAnnotations,
      inputSchema: {
        profile: ProfileInputSchema.describe(
          "Confirmed environment profile. Required fields are defined in data/steering.json.",
        ),
      },
    },
    async (args) => {
      const output = assessEnvironment(steering, args.profile);
      return result(output.text, output.structured as Record<string, unknown>);
    },
  );

  server.registerTool(
    "recommend_for_client",
    {
      title: "Environment-gated VirtualBox MCP recommendations",
      description:
        "Recommend servers only from a confirmed environment profile. Returns needs_input or review instead of ranking when context is incomplete. Hard gates are enforced in code.",
      annotations: readOnlyAnnotations,
      inputSchema: {
        profile: ProfileInputSchema.describe(
          "Confirmed environment profile from assess_environment. No values are inferred.",
        ),
        topK: z.number().int().min(1).max(10).default(3).describe("Number of recommendations."),
      },
    },
    async (args) => {
      const gated = recommendWithSteering(landscape, steering, {
        profile: args.profile,
        topK: args.topK,
      });
      const output = await decorateWithRemoteDecision(
        gated,
        process.env.AWESOME_VBOX_DECISION_ENDPOINT,
      );
      return result(output.text, output.structured as Record<string, unknown>);
    },
  );

  server.registerTool(
    "status",
    {
      title: "Landscape data status",
      description: "Data age, server count, and metric sources from the awesome-virtualbox-mcp index.",
      annotations: readOnlyAnnotations,
      inputSchema: {},
    },
    async () => {
      const output = status(landscape);
      return result(output.text, output.structured as Record<string, unknown>);
    },
  );

  await server.connect(new StdioServerTransport());
}

main().catch((error: unknown) => {
  console.error("Failed to start awesome-virtualbox-mcp:", error);
  process.exitCode = 1;
});
