#!/usr/bin/env node
import { chromium } from "@playwright/test";
import fs from "node:fs/promises";
import path from "node:path";

function arg(name, fallback) {
  const index = process.argv.indexOf(name);
  if (index === -1 || index + 1 >= process.argv.length) {
    return fallback;
  }
  return process.argv[index + 1];
}

const url = arg("--url", process.env.APEX_DEMO_URL || "http://localhost:8088");
const outDir = path.resolve(arg("--out", "artifacts/demo"));
const shotDir = path.join(outDir, "screenshots");
const videoDir = path.join(outDir, "video-raw");
await fs.mkdir(shotDir, { recursive: true });
await fs.mkdir(videoDir, { recursive: true });

const browser = await chromium.launch({ headless: true });
const context = await browser.newContext({
  viewport: { width: 1440, height: 1000 },
  recordVideo: { dir: videoDir, size: { width: 1440, height: 1000 } }
});
const page = await context.newPage();

async function capture(name, title) {
  await page.waitForTimeout(700);
  const file = path.join(shotDir, `${name}.png`);
  await page.screenshot({ path: file, fullPage: true });
  return { name, title, file: path.relative(outDir, file) };
}

async function clickScreen(label) {
  await page.getByRole("button", { name: label }).click({ timeout: 8000 });
}

const frames = [];
await page.goto(url, { waitUntil: "networkidle", timeout: 30000 });
frames.push(await capture("01-mission-brief", "Mission Brief"));
await clickScreen("Environment Map");
frames.push(await capture("02-environment-map", "Environment Map"));
await clickScreen("Attack Graph");
frames.push(await capture("03-attack-graph", "Attack Graph"));
await clickScreen("Timeline Replay");
await page.getByTestId("timeline-play").click({ timeout: 5000 });
await page.waitForTimeout(1200);
frames.push(await capture("04-timeline-replay", "Timeline Replay"));
await clickScreen("Telemetry Explorer");
frames.push(await capture("05-telemetry-explorer", "Telemetry Explorer"));
await clickScreen("Control Optimizer");
await page.getByTestId("optimizer-toggle").click({ timeout: 5000 });
frames.push(await capture("06-control-optimizer", "Control Optimizer"));
await clickScreen("Student Workspace");
frames.push(await capture("07-student-workspace", "Student Workspace"));
await clickScreen("Arena");
frames.push(await capture("08-arena", "Arena"));
await clickScreen("Teleprompter");
frames.push(await capture("09-teleprompter", "Teleprompter"));

const video = page.video();
await page.close();

let videoPath = null;
if (video) {
  videoPath = path.join(outDir, "apex-demo.webm");
  await video.saveAs(videoPath);
}
await context.close();
await browser.close();

const html = `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>APEX Range Screencast</title>
  <style>
    body{margin:0;background:#0A0E14;color:#E6EDF3;font-family:Inter,Arial,sans-serif}
    main{max-width:1180px;margin:0 auto;padding:32px}
    h1{font-size:34px;margin:0 0 8px}
    p{color:#9FB1C5;line-height:1.55}
    video,img{width:100%;border:1px solid #253142;background:#0D131C}
    section{margin:28px 0;padding-top:18px;border-top:1px solid #1D2938}
    .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px}
    figure{margin:0;background:#0D131C;padding:12px;border:1px solid #1D2938}
    figcaption{margin-top:8px;color:#27D3C3;font-weight:700}
  </style>
</head>
<body>
<main>
  <h1>APEX Range Screencast</h1>
  <p>Recorded against ${url}. This walkthrough shows mission framing, topology, attack graph replay, telemetry, controls, student workspace, arena, and teleprompter.</p>
  ${videoPath ? `<video controls src="apex-demo.webm"></video>` : `<p>No video file was produced. Screenshots below are still available.</p>`}
  <section>
    <h2>Key Frames</h2>
    <div class="grid">
      ${frames.map((frame) => `<figure><img src="${frame.file}" alt="${frame.title}"><figcaption>${frame.title}</figcaption></figure>`).join("")}
    </div>
  </section>
</main>
</body>
</html>
`;
await fs.writeFile(path.join(outDir, "screencast.html"), html, "utf8");
await fs.writeFile(path.join(outDir, "screencast.json"), JSON.stringify({ url, video: videoPath ? "apex-demo.webm" : null, frames }, null, 2), "utf8");
console.log(`screencast written to ${path.join(outDir, "screencast.html")}`);
