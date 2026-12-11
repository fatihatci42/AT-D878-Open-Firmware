#!/usr/bin/env node
/**
 * Copyright 2026 TA2VIP
 * Licensed under the Apache License, Version 2.0
 *
 * Build a 256 MB (2 Gbit / 2048 blocks) SPI NAND image from user-supplied
 * AnyTone icon/font resources (.CDI + .CDD) and pre-initialize it with a
 * user-supplied firmware (.CDD) inside the headless ARM Cortex-M4F simulator.
 *
 * Usage:
 *   node init_nand_image.cjs --icon-dir <dir> --fw <firmware.cdd> [--out nand_256mb.spi]
 * Or via environment variables:
 *   D878_ICON_DIR, D878_FW_PATH, D878_NAND_OUT
 */
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const TOTAL_PAGES = 131072; // 2048 blocks * 64 pages
const DATA_BYTES = 2048;
const SPARE_BYTES = 64;
const PAGE_BYTES = DATA_BYTES + SPARE_BYTES;
const NAND_SIZE = TOTAL_PAGES * DATA_BYTES; // 256 MB (268,435,456 bytes)
const ENTRY_SIZE = 278;

function getArg(flag, envName) {
  const idx = process.argv.indexOf(flag);
  if (idx !== -1 && process.argv[idx + 1]) return process.argv[idx + 1];
  return process.env[envName] || "";
}

const iconDir = getArg("--icon-dir", "D878_ICON_DIR");
const fwPath = getArg("--fw", "D878_FW_PATH");
const outPath = getArg("--out", "D878_NAND_OUT") || path.join(__dirname, "nand_256mb.spi");
const simHtmlPath = path.join(__dirname, "index.html");

if (!iconDir || !fwPath || !fs.existsSync(iconDir) || !fs.existsSync(fwPath)) {
  console.error("Usage: node init_nand_image.cjs --icon-dir <path-to-icon-pack-dir> --fw <path-to-firmware.cdd> [--out nand_256mb.spi]");
  console.error("No proprietary icon or firmware assets are bundled with this simulator.");
  process.exit(1);
}

const dirFiles = fs.readdirSync(iconDir);
const cdiFile = dirFiles.find((f) => f.toUpperCase().endsWith(".CDI"));
const cddFile = dirFiles.find((f) => f.toUpperCase().endsWith(".CDD"));
if (!cdiFile || !cddFile) {
  console.error("Could not find matching .CDI and .CDD icon pack files inside:", iconDir);
  process.exit(1);
}

const cdiPath = path.join(iconDir, cdiFile);
const cddPath = path.join(iconDir, cddFile);

function buildInitialIconNand() {
  const cdi = fs.readFileSync(cdiPath);
  const cdd = fs.readFileSync(cddPath);
  const nand = Buffer.alloc(NAND_SIZE, 0xFF);

  const numEntries = Math.floor(cdi.length / ENTRY_SIZE);
  let placed = 0;
  let totalBytes = 0;

  for (let i = 0; i < numEntries; i++) {
    const off = i * ENTRY_SIZE;
    const nameRaw = cdi.subarray(off, off + 256);
    const nullIdx = nameRaw.indexOf(0);
    const name = nameRaw.subarray(0, nullIdx < 0 ? 256 : nullIdx).toString("ascii").trim();
    if (!name) continue;

    const meta = off + 256;
    const nandAddr = cdi.readUInt32LE(meta);
    let dataSize = cdi.readUInt32LE(meta + 4);
    const cddOff = cdi.readUInt32LE(meta + 8);

    if (nandAddr + dataSize > NAND_SIZE) continue;
    if (cddOff >= cdd.length) continue;
    if (cddOff + dataSize > cdd.length) dataSize = cdd.length - cddOff;

    cdd.copy(nand, nandAddr, cddOff, cddOff + dataSize);
    placed++;
    totalBytes += dataSize;
  }

  // Page 0: bad block count = 0
  nand.writeUInt32LE(0, 0x1F4);
  // Block 0, Page 63: factory block validity marker
  Buffer.from("CHECKING BLOCK FOR VALID.", "ascii").copy(nand, 63 * DATA_BYTES + 0x700);

  return { nand, placed, totalBytes };
}

function createSimSandbox() {
  const html = fs.readFileSync(simHtmlPath, "utf8");
  const match = html.match(/<script>([\s\S]*?)<\/script>/);
  if (!match) throw new Error("Could not extract <script> from index.html");

  const els = new Map();
  const makeEl = (id) => ({
    id,
    textContent: "",
    innerHTML: "",
    value: id === "slBat" ? "2350" : (id === "slRxAudio" ? "650" : "0"),
    checked: true,
    disabled: false,
    hidden: false,
    style: {},
    className: "",
    dataset: {},
    classList: { toggle() {}, add() {}, remove() {} },
    addEventListener() {},
    getContext() {
      return {
        createImageData: (w, h) => ({ width: w, height: h, data: new Uint8ClampedArray(w * h * 4) }),
        putImageData() {},
        fillRect() {},
      };
    },
  });

  let fakeNow = 1000;
  const sandbox = {
    console, Math, Uint8Array, Uint16Array, Uint32Array, Int32Array,
    Uint8ClampedArray, ArrayBuffer, DataView, Map, Set, Date,
    performance: { now: () => fakeNow },
    location: { protocol: "file:" },
    document: {
      documentElement: { lang: "en" },
      title: "",
      getElementById: (id) => {
        if (!els.has(id)) els.set(id, makeEl(id));
        return els.get(id);
      },
      querySelectorAll: () => [],
      addEventListener: () => {},
    },
    window: { addEventListener: () => {}, location: { protocol: "file:" } },
    requestAnimationFrame: () => {},
    fetch: async () => ({ ok: false, status: 404 }),
    AudioContext: function () {},
    advanceNow: (ms) => { fakeNow += ms; },
  };

  vm.createContext(sandbox);
  vm.runInContext(match[1], sandbox);
  return sandbox;
}

async function main() {
  const { nand, placed, totalBytes } = buildInitialIconNand();
  const fw = fs.readFileSync(fwPath);
  const sandbox = createSimSandbox();

  await sandbox.loadNandFile(
    { name: "initial_icons.spi", arrayBuffer: async () => nand.buffer.slice(nand.byteOffset, nand.byteOffset + nand.byteLength) },
    false
  );
  await sandbox.loadFirmwareFile(
    { name: path.basename(fwPath), arrayBuffer: async () => fw.buffer.slice(fw.byteOffset, fw.byteOffset + fw.byteLength) },
    true
  );

  const stats = vm.runInContext(`(() => {
    function runBatch(steps) {
      for (let i = 0; i < steps; i++) {
        if (R[15] === 0x08007de0 && R[4] > 1000 && R[2] < R[4]) R[2] = R[4];
        cpuStep();
        if ((i & 0x3FFF) === 0) advanceNow(10);
      }
    }

    let stableCount = 0, prevPages = 0;
    for (let m = 0; m < 40; m++) {
      runBatch(1000000);
      if (nandPages.size > 2500 && backlightDuty > 0 && nandPages.size === prevPages) {
        if (++stableCount >= 3) break;
      } else {
        stableCount = 0;
      }
      prevPages = nandPages.size;
    }

    pulseKey("MENU");
    let booted = false;
    for (let m = 0; m < 40; m++) {
      runBatch(2000000);
      let atN = 0;
      for (let r = 0; r < 128; r++) if (at1846Regs[r]) atN++;
      if (control === 2 && sctHpi.bootCount >= 2048 && atN > 20) {
        booted = true;
        break;
      }
    }
    if (!booted) throw new Error("Firmware did not reach Main Screen during NAND initialization");

    runBatch(8000000);

    let hasOob = false;
    let maxPage = 0;
    const pageEntries = [];
    for (const [pageIdx, pageData] of nandPages.entries()) {
      pageEntries.push([pageIdx, new Uint8Array(pageData)]);
      if (pageIdx > maxPage) maxPage = pageIdx;
      for (let j = 2048; j < 2112; j++) {
        if (pageData[j] !== 0xFF) { hasOob = true; break; }
      }
    }

    return { cycles, pages: nandPages.size, maxPage, hasOob, sctBoot: sctHpi.bootCount, ctrl: control, pageEntries };
  })()`, sandbox);

  const stride = stats.hasOob ? PAGE_BYTES : DATA_BYTES;
  const outBuf = Buffer.alloc(TOTAL_PAGES * stride, 0xFF);
  for (const [pageIdx, pageData] of stats.pageEntries) {
    if (pageIdx < 0 || pageIdx >= TOTAL_PAGES) continue;
    Buffer.from(pageData.buffer, pageData.byteOffset, stride).copy(outBuf, pageIdx * stride);
  }
  outBuf.fill(0x00, 0x5F40 * stride, 0x5F40 * stride + 15);
  outBuf.fill(0x00, 0x5F80 * stride, 0x5F80 * stride + 15);
  fs.writeFileSync(outPath, outBuf);

  console.log(`ICON_RESOURCES=${placed} ICON_BYTES=${totalBytes} PAGES=${stats.pages} MAX_PAGE=${stats.maxPage}`);
  console.log(`HAS_OOB=${stats.hasOob} STRIDE=${stride} OUT_BYTES=${outBuf.length} CYCLES=${stats.cycles}`);
  console.log(`OUTPUT=${outPath}`);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
