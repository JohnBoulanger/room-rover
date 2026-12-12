/**
 * `npm run record -- --replay <file> --trial <n> --out <file>` writes an MP4, a GIF (`--gif`,
 * 12 frames per second at 4 times the speed), or one PNG (`--at <seconds>`). It needs Chrome or
 * Edge (`--browser <path>`) and ffmpeg on PATH. It closes the browser and removes its `home-
 * replay-*` profile folder in the temp folder also when it fails.
 *
 * The recorder also takes `--until <seconds>` to stop at that time of the replay, and `--hold
 * <seconds>` to repeat the last frame. At a `--speed` other than 1, each frame shows the speed,
 * for example `3x`, in the lower right corner. `--look-speed <n>` plays each look of the car at
 * that speed in place of `--speed`, with a short ramp between them (`src/pace.ts`), so the
 * camera views of a turn do not blur.
 */
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";

const APP = fileURLToPath(new URL("../dist/", import.meta.url));
const CALLED_FROM = process.env.INIT_CWD ?? process.cwd();
const BROWSERS = [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
  ...(process.env.LOCALAPPDATA ? [join(process.env.LOCALAPPDATA, "Google/Chrome/Application/chrome.exe")] : []),
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "/usr/bin/microsoft-edge",
];
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".jpg": "image/jpeg" };
const GIF = { fps: "12", speed: "4", size: "960x540" };
const BROWSER_EXIT_MS = 5000;
const USAGE =
  "npm run record -- --replay <file> --trial <n> --out <file.mp4|file.gif|file.png> " +
  "[--views <folder>] [--fps 30] [--size 1280x720] [--speed 1] [--look-speed <n>] [--until <seconds>] [--hold <seconds>] [--at <seconds>] " +
  "[--gif] [--browser <path>]";
const SPEED_LABEL =
  "position:fixed;right:12px;bottom:10px;z-index:99;padding:2px 8px;border-radius:4px;" +
  "background:rgba(0,0,0,0.55);color:#fff;font:600 15px/1.4 system-ui,sans-serif;pointer-events:none";

function options() {
  const { values } = parseArgs({
    options: {
      replay: { type: "string" },
      views: { type: "string" },
      trial: { type: "string", default: "0" },
      out: { type: "string" },
      fps: { type: "string" },
      size: { type: "string" },
      speed: { type: "string" },
      "look-speed": { type: "string" },
      until: { type: "string" },
      hold: { type: "string", default: "0" },
      at: { type: "string", default: "0" },
      gif: { type: "boolean", default: false },
      browser: { type: "string" },
    },
  });
  if (values.replay === undefined || values.out === undefined) throw new Error(`Usage: ${USAGE}`);
  const kind = values.gif || extname(values.out) === ".gif" ? "gif" : extname(values.out) === ".png" ? "png" : "mp4";
  const [width, height] = (values.size ?? (kind === "gif" ? GIF.size : "1280x720")).split("x").map(Number);
  if (!(width > 0 && height > 0)) throw new Error(`--size must look like 1280x720, got ${values.size}.`);
  for (const name of ["speed", "look-speed", "fps"]) {
    if (values[name] !== undefined && !(Number(values[name]) > 0)) throw new Error(`--${name} must be more than 0.`);
  }
  for (const name of ["until", "hold"]) {
    if (values[name] !== undefined && !(Number(values[name]) >= 0)) throw new Error(`--${name} must be 0 or more seconds.`);
  }
  const browser = values.browser ?? BROWSERS.find((path) => existsSync(path));
  if (browser === undefined) throw new Error("No Chrome or Edge found. Give its path with --browser.");
  return {
    replay: resolve(CALLED_FROM, values.replay),
    views: values.views === undefined ? null : resolve(CALLED_FROM, values.views),
    trial: Number(values.trial),
    out: resolve(CALLED_FROM, values.out),
    kind,
    fps: Number(values.fps ?? (kind === "gif" ? GIF.fps : "30")),
    speed: Number(values.speed ?? (kind === "gif" ? GIF.speed : "1")),
    lookSpeed: values["look-speed"] === undefined ? null : Number(values["look-speed"]),
    at: Number(values.at),
    until: values.until === undefined ? null : Number(values.until),
    hold: Number(values.hold),
    width,
    height,
    browser,
  };
}

const inside = (folder, path) => join(folder, normalize(`/${decodeURIComponent(path)}`).replace(/^([/\\])+/, ""));

function serve(replay, views) {
  const server = createServer(async (request, response) => {
    const path = new URL(request.url ?? "/", "http://localhost").pathname;
    const file =
      path === "/replay.json" ? replay : views !== null && path.startsWith("/views/") ? inside(views, path.slice(7)) : inside(APP, path);
    try {
      const body = await readFile(file);
      response.writeHead(200, { "content-type": TYPES[extname(file)] ?? "application/octet-stream" });
      response.end(body);
    } catch {
      response.writeHead(404);
      response.end();
    }
  });
  return new Promise((done) => server.listen(0, "127.0.0.1", () => done(server)));
}

function startBrowser(path, profile) {
  const browser = spawn(path, [
    "--headless=new",
    "--remote-debugging-port=0",
    `--user-data-dir=${profile}`,
    "--no-first-run",
    "--no-default-browser-check",
    "--hide-scrollbars",
    "--force-color-profile=srgb",
    "about:blank",
  ], { stdio: "ignore" });
  const exited = new Promise((done) => {
    browser.once("exit", done);
    browser.once("error", done);
  });
  return { browser, exited };
}

async function devtoolsAddress(path, profile) {
  const portFile = join(profile, "DevToolsActivePort");
  for (let tries = 0; tries < 100; tries += 1) {
    const text = await readFile(portFile, "utf8").catch(() => "");
    const [port, address] = text.split("\n");
    if (port && address) return `ws://127.0.0.1:${port}${address.trim()}`;
    await new Promise((done) => setTimeout(done, 100));
  }
  throw new Error(`${path} did not open its DevTools port.`);
}

async function connect(address) {
  const socket = new WebSocket(address);
  await new Promise((done, failed) => {
    socket.addEventListener("open", done, { once: true });
    socket.addEventListener("error", failed, { once: true });
  });
  let last = 0;
  const waiting = new Map();
  socket.addEventListener("message", (event) => {
    const message = JSON.parse(event.data);
    const reply = waiting.get(message.id);
    if (reply === undefined) return;
    waiting.delete(message.id);
    reply(message);
  });
  const send = (method, params = {}, sessionId = undefined) =>
    new Promise((done, failed) => {
      last += 1;
      waiting.set(last, (message) => (message.error ? failed(new Error(`${method}: ${message.error.message}`)) : done(message.result)));
      socket.send(JSON.stringify({ id: last, method, params, sessionId }));
    });
  return { socket, send };
}

async function openPage(send, url, width, height) {
  const { targetId } = await send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await send("Target.attachToTarget", { targetId, flatten: true });
  const page = (method, params) => send(method, params, sessionId);
  await page("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false });
  await page("Page.navigate", { url });
  const evaluate = async (expression) => {
    const result = await page("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
    const details = result.exceptionDetails;
    if (details) throw new Error((details.exception?.description ?? details.text).split("\n")[0]);
    return result.result.value;
  };
  await evaluate(
    "new Promise((done, failed) => { const wait = () => (window.replay ? window.replay.ready.then(done, failed) : setTimeout(wait, 50)); wait(); })",
  );
  await evaluate("document.fonts.ready.then(() => document.fonts.status)");
  const shot = async () => Buffer.from((await page("Page.captureScreenshot", { format: "png" })).data, "base64");
  return { evaluate, shot };
}

function encoder(options) {
  const video = options.kind === "gif"
    ? ["-vf", `fps=${options.fps},split[a][b];[a]palettegen=stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=4`, "-loop", "0"]
    : ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-movflags", "+faststart"];
  const ffmpeg = spawn("ffmpeg", ["-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", String(options.fps), "-c:v", "png", "-i", "-", ...video, options.out], {
    stdio: ["pipe", "inherit", "inherit"],
  });
  const finished = new Promise((done, failed) => {
    ffmpeg.on("error", (error) => failed(new Error(`ffmpeg did not start. Put ffmpeg on PATH. ${error.message}`)));
    ffmpeg.on("exit", (code) => (code === 0 ? done() : failed(new Error(`ffmpeg stopped with code ${code}.`))));
  });
  finished.catch(() => undefined);
  ffmpeg.stdin.on("error", () => undefined);
  const stopped = finished.then(() => {
    throw new Error("ffmpeg stopped before it got all the frames.");
  });
  stopped.catch(() => undefined);
  const write = (frame) =>
    Promise.race([new Promise((done) => (ffmpeg.stdin.write(frame) ? done() : ffmpeg.stdin.once("drain", done))), stopped]);
  const close = () => {
    ffmpeg.stdin.end();
    return finished;
  };
  return { write, close };
}

async function stopBrowser(browser, exited, send) {
  if (browser.exitCode === null && browser.signalCode === null) {
    await send?.("Browser.close").catch(() => undefined);
    const timer = new Promise((done) => setTimeout(done, BROWSER_EXIT_MS, "late"));
    if ((await Promise.race([exited, timer])) === "late") {
      browser.kill();
      await exited;
    }
  }
}

/** The label of the nearer of the two set speeds, so a ramp does not show odd numbers. */
function speedLabel(speed, pace) {
  const nearer = Math.abs(speed - pace.lookSpeed) < Math.abs(speed - pace.speed) ? pace.lookSpeed : pace.speed;
  return `${nearer}x`;
}

async function render(chosen, page) {
  const duration = await page.evaluate("window.replay.duration()");
  if (chosen.kind === "png") {
    await page.evaluate(`window.replay.renderAt(${chosen.at})`);
    await writeFile(chosen.out, await page.shot());
    process.stdout.write(`Wrote the frame at ${chosen.at} s of ${duration.toFixed(1)} s to ${chosen.out}.\n`);
    return;
  }
  const end = Math.min(duration, chosen.until ?? duration);
  const pace = { speed: chosen.speed, lookSpeed: chosen.lookSpeed ?? chosen.speed };
  const { times, speeds } = await page.evaluate(`window.replay.pace(${JSON.stringify(pace)}, ${chosen.fps}, ${end})`);
  const frames = times.length;
  const held = Math.round(chosen.hold * chosen.fps);
  const labelled = pace.speed !== 1 || pace.lookSpeed !== 1;
  if (labelled) {
    await page.evaluate(
      `{ const tag = document.createElement("div"); tag.id = "speed-label"; ` +
        `tag.style.cssText = ${JSON.stringify(SPEED_LABEL)}; document.body.append(tag); }`,
    );
  }
  const output = encoder(chosen);
  let last = null;
  let shownLabel = null;
  for (let frame = 0; frame < frames; frame += 1) {
    const label = speedLabel(speeds[frame], pace);
    if (labelled && label !== shownLabel) {
      await page.evaluate(`document.getElementById("speed-label").textContent = ${JSON.stringify(label)}`);
      shownLabel = label;
    }
    await page.evaluate(`window.replay.renderAt(${times[frame]})`);
    last = await page.shot();
    await output.write(last);
    if (frame % (chosen.fps * 10) === 0) process.stdout.write(`frame ${frame + 1} of ${frames + held}\n`);
  }
  for (let frame = 0; frame < held; frame += 1) await output.write(last);
  await output.close();
  const total = frames + held;
  process.stdout.write(`Wrote ${total} frames, ${(total / chosen.fps).toFixed(1)} s of video, to ${chosen.out}.\n`);
}

async function record() {
  const chosen = options();
  const server = await serve(chosen.replay, chosen.views);
  const profile = await mkdtemp(join(tmpdir(), "home-replay-"));
  const { browser, exited } = startBrowser(chosen.browser, profile);
  let connection = null;
  try {
    connection = await connect(await devtoolsAddress(chosen.browser, profile));
    const url = `http://127.0.0.1:${server.address().port}/index.html?record&replay=/replay.json&trial=${chosen.trial}${chosen.views === null ? "" : "&views=/views/views.json"}`;
    await render(chosen, await openPage(connection.send, url, chosen.width, chosen.height));
  } finally {
    await stopBrowser(browser, exited, connection?.send);
    connection?.socket.close();
    server.close();
    await rm(profile, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }).catch((error) =>
      process.stderr.write(`The browser profile ${profile} is still there: ${error.message}\n`),
    );
  }
}

record().catch((error) => {
  process.stderr.write(`${error.message}\n`);
  process.exitCode = 1;
});
