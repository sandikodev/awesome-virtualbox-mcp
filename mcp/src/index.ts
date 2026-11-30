#!/usr/bin/env node
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";
import {
  compareServers,
  getBlindspots,
  listServers,
  loadLandscape,
  recommendForClient,
  status,
} from "./landscape.js";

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

  const server = new McpServer(
    { name: "awesome-virtualbox-mcp", version: "1.0.0" },
    { capabilities: { tools: {} } },
  );

  server.registerTool(
    "list_virtualbox_mcp_servers",
    {
      title: "Daftar MCP server VirtualBox",
      description:
        "Daftar komunitas MCP server VirtualBox beserta metrik aktivitas, fitur utama, dan kebutuhan idealnya. Hanya membaca indeks lokal.",
      annotations: readOnlyAnnotations,
      inputSchema: {
        format: z.enum(["text", "json"]).default("text").describe("Format keluaran."),
        limit: z.number().int().min(1).max(50).default(20).describe("Jumlah maksimum server."),
        need: z.string().optional().describe("Filter kata kunci, misalnya 'serial' atau 'forensik'."),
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
      title: "Bandingkan MCP server VirtualBox",
      description:
        "Bandingkan dua sampai lima server berdasarkan metrik, runtime, dukungan client, dan matriks fitur.",
      annotations: readOnlyAnnotations,
      inputSchema: {
        servers: z
          .array(z.string().min(1))
          .min(2)
          .max(5)
          .describe("id, repo, atau nama server yang akan dibandingkan."),
        dimensions: z
          .array(z.string().min(1))
          .optional()
          .describe("Dimensi tertentu; kosongkan untuk matriks lengkap."),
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
      title: "Blindspot MCP server VirtualBox",
      description:
        "Ambil blindspot lintas ekosistem atau blindspot spesifik sebuah server, lengkap dengan celah kontribusi.",
      annotations: readOnlyAnnotations,
      inputSchema: {
        server: z.string().optional().describe("id, repo, atau nama server; kosongkan untuk semua."),
      },
    },
    async (args) => {
      const output = getBlindspots(landscape, args);
      return result(output.text, output.structured as Record<string, unknown>);
    },
  );

  server.registerTool(
    "recommend_for_client",
    {
      title: "Rekomendasi MCP VirtualBox per client",
      description:
        "Rekomendasi server berdasarkan client MCP dan kebutuhan (misalnya GUI, serial console, read-only, forensik, atau hemat token).",
      annotations: readOnlyAnnotations,
      inputSchema: {
        client: z
          .string()
          .min(1)
          .describe("Nama client: opencode, antigravity, claude-code, codex, gemini-cli, pi, cursor, vscode."),
        need: z.string().optional().describe("Kebutuhan dalam bahasa alami."),
        topK: z.number().int().min(1).max(10).default(3).describe("Jumlah rekomendasi."),
      },
    },
    async (args) => {
      const output = recommendForClient(landscape, args);
      return result(output.text, output.structured as Record<string, unknown>);
    },
  );

  server.registerTool(
    "status",
    {
      title: "Status data landscape",
      description: "Umur data, jumlah server, dan sumber metrik dari indeks awesome-virtualbox-mcp.",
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
  console.error("Gagal menjalankan awesome-virtualbox-mcp:", error);
  process.exitCode = 1;
});
