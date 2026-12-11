/**
 * Copyright 2026 TA2VIP
 * Licensed under the Apache License, Version 2.0
 */
"use strict";

const { createServer } = require("node:http");
const { createReadStream, existsSync, statSync } = require("node:fs");
const { join } = require("node:path");
const { spawn } = require("node:child_process");

const fwPath = process.env.D878_FW_PATH || join(__dirname, "firmware.cdd");
const nandPath = process.env.D878_NAND_PATH || join(__dirname, "nand_256mb.spi");

const files = new Map([
  ["/", [join(__dirname, "index.html"), "text/html; charset=utf-8"]],
  ["/index.html", [join(__dirname, "index.html"), "text/html; charset=utf-8"]],
]);
if (existsSync(fwPath)) files.set("/default-firmware.cdd", [fwPath, "application/octet-stream"]);
if (existsSync(nandPath)) files.set("/default-nand.spi", [nandPath, "application/octet-stream"]);

const server = createServer((request, response) => {
  const file = files.get(request.url);
  if ((request.method !== "GET" && request.method !== "HEAD") || !file) {
    response.writeHead(404).end();
    return;
  }
  const [path, contentType] = file;
  let length;
  try {
    length = statSync(path).size;
  } catch (error) {
    response.writeHead(404).end();
    console.error(error.message);
    return;
  }
  response.writeHead(200, { "Content-Type": contentType, "Content-Length": length });
  if (request.method === "HEAD") { response.end(); return; }
  createReadStream(path).on("error", (error) => response.destroy(error)).pipe(response);
});

server.listen(Number(process.env.D878_SIM_PORT ?? 0), "127.0.0.1", () => {
  const url = "http://127.0.0.1:" + server.address().port + "/";
  console.log("TA2VIP AT-D878UV II Plus Simulator: " + url);
  if (process.platform === "win32" && !process.argv.includes("--no-browser")) {
    const browser = spawn("explorer.exe", [url], { detached: true, stdio: "ignore", windowsHide: true });
    browser.on("error", (error) => console.error(error.message));
    browser.unref();
  }
});
