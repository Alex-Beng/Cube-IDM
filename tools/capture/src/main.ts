import { connectGanCube, type GanCubeConnection, type GanCubeEvent } from "gan-web-bluetooth";

type CaptureEvent = Record<string, unknown> & {
  type: string;
  timestamp: number;
  perfMs: number;
  videoSeconds: number | null;
};

type Marker = { kind: string; label?: string; perfMs: number; videoSeconds: number | null };

type CaptureDoc = {
  schema: "cube-idm/capture/v1";
  captureId: string;
  startedAt: string;
  recording: {
    startPerfMs: number | null;
    stopPerfMs: number | null;
    durationMs: number | null;
    fileName: string | null;
    mimeType: string | null;
    video: Record<string, unknown> | null;
  };
  cube: {
    deviceName: string | null;
    hardware: Record<string, unknown> | null;
    initialFacelets: string | null;
    lastFacelets: string | null;
    events: CaptureEvent[];
  };
  session: {
    sessionId: string;
    cuberId: string;
    cubeModel: string;
    lighting: string;
    scramble: string;
    camera: string;
    solvedEndpoint: boolean;
    consent: boolean;
  };
  markers: Marker[];
};

const $ = <T extends HTMLElement>(id: string): T => {
  const element = document.getElementById(id);
  if (!element) throw new Error(`missing #${id}`);
  return element as T;
};

const preview = $<HTMLVideoElement>("preview");
const cameraButton = $<HTMLButtonElement>("camera");
const cubeButton = $<HTMLButtonElement>("cube");
const startButton = $<HTMLButtonElement>("start");
const stopButton = $<HTMLButtonElement>("stop");
const markerButton = $<HTMLButtonElement>("marker");
const saveJsonButton = $<HTMLButtonElement>("saveJson");
const saveVideoButton = $<HTMLButtonElement>("saveVideo");
const cameraStatus = $<HTMLSpanElement>("cameraStatus");
const cubeStatus = $<HTMLSpanElement>("cubeStatus");
const recordStatus = $<HTMLSpanElement>("recordStatus");
const elapsedLabel = $<HTMLSpanElement>("elapsed");
const countLabel = $<HTMLSpanElement>("count");
const log = $<HTMLDivElement>("log");

let stream: MediaStream | null = null;
let recorder: MediaRecorder | null = null;
let chunks: BlobPart[] = [];
let videoBlob: Blob | null = null;
let videoExtension = "webm";
let startPerfMs: number | null = null;
let stopPerfMs: number | null = null;
let captureStartedAt: string | null = null;
let timer: number | null = null;
let captureId = makeId();
let cubeConnection: GanCubeConnection | null = null;
let audioContext: AudioContext | null = null;
let initialFacelets: string | null = null;
let lastFacelets: string | null = null;
let hardware: Record<string, unknown> | null = null;
let cubeEvents: CaptureEvent[] = [];
let markers: Marker[] = [];
let lastGyroMs = -Infinity;

function makeId(): string {
  const now = new Date();
  const stamp = now.toISOString().replace(/[-:]/g, "").replace(/\.\d+Z$/, "").replace("T", "-");
  return `${stamp}-${Math.random().toString(36).slice(2, 7)}`;
}

function safeName(value: string): string {
  return value.replace(/[^a-zA-Z0-9._-]+/g, "-").replace(/^-+|-+$/g, "") || "capture";
}

function note(message: string): void {
  const line = document.createElement("div");
  line.textContent = `${new Date().toLocaleTimeString()} ${message}`;
  log.append(line);
  log.scrollTop = log.scrollHeight;
}

function videoSeconds(perfMs: number): number | null {
  return startPerfMs === null ? null : (perfMs - startPerfMs) / 1000;
}

function syncButtons(): void {
  const recording = recorder?.state === "recording";
  cameraButton.disabled = recording || !!stream;
  cubeButton.disabled = recording || !!cubeConnection;
  startButton.disabled = recording || !stream;
  stopButton.disabled = !recording;
  markerButton.disabled = !recording;
  saveJsonButton.disabled = recording || !startPerfMs;
  saveVideoButton.disabled = recording || !videoBlob;
}

function ensureAudioContext(): AudioContext {
  if (!audioContext) audioContext = new AudioContext();
  if (audioContext.state === "suspended") void audioContext.resume();
  return audioContext;
}

function playBeep(): void {
  const context = ensureAudioContext();
  const oscillator = context.createOscillator();
  const gain = context.createGain();
  oscillator.frequency.value = 880;
  gain.gain.value = 0.18;
  oscillator.connect(gain).connect(context.destination);
  oscillator.start();
  oscillator.stop(context.currentTime + 0.16);
}

function addMarker(kind: string, label?: string): void {
  const perfMs = performance.now();
  markers.push({ kind, label, perfMs, videoSeconds: videoSeconds(perfMs) });
  note(`marker ${kind}${label ? `: ${label}` : ""} at ${(videoSeconds(perfMs) ?? 0).toFixed(3)}s`);
  countLabel.textContent = String(cubeEvents.length);
}

function handleCubeEvent(event: GanCubeEvent): void {
  if (event.type === "HARDWARE") {
    hardware = { ...event };
    cubeStatus.textContent = event.hardwareName ?? cubeConnection?.deviceName ?? "connected";
    cubeStatus.className = "ok";
    note(`cube hardware: ${event.hardwareName ?? "unknown"}${event.softwareVersion ? ` fw ${event.softwareVersion}` : ""}`);
    return;
  }
  if (event.type === "FACELETS") {
    if (initialFacelets === null) initialFacelets = event.facelets;
    lastFacelets = event.facelets;
    if (recorder?.state === "recording") {
      cubeEvents.push({ ...event, perfMs: event.timestamp, videoSeconds: videoSeconds(event.timestamp) });
    }
    return;
  }
  if (recorder?.state !== "recording") return;
  if (event.type === "GYRO") {
    if (event.timestamp - lastGyroMs < 50) return;
    lastGyroMs = event.timestamp;
  }
  cubeEvents.push({ ...event, perfMs: event.timestamp, videoSeconds: videoSeconds(event.timestamp) });
  countLabel.textContent = String(cubeEvents.length);
  if (event.type === "MOVE") {
    note(`move ${event.move} at ${(videoSeconds(event.timestamp) ?? 0).toFixed(3)}s`);
  }
}

async function connectCamera(): Promise<void> {
  try {
    const audio = $<HTMLInputElement>("audio").checked;
    stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 1920 }, height: { ideal: 1080 }, frameRate: { ideal: 60 } },
      audio,
    });
    preview.srcObject = stream;
    const settings = stream.getVideoTracks()[0]?.getSettings();
    cameraStatus.textContent = `${settings?.width ?? "?"}x${settings?.height ?? "?"} @ ${settings?.frameRate ?? "?"}fps`;
    cameraStatus.className = "ok";
    note("camera connected");
  } catch (error) {
    cameraStatus.textContent = String(error);
    cameraStatus.className = "bad";
  }
  syncButtons();
}

async function connectCube(): Promise<void> {
  try {
    cubeConnection = await connectGanCube();
    cubeStatus.textContent = cubeConnection.deviceName;
    cubeStatus.className = "ok";
    cubeConnection.events$.subscribe(handleCubeEvent);
    await cubeConnection.sendCubeCommand({ type: "REQUEST_HARDWARE" });
    await cubeConnection.sendCubeCommand({ type: "REQUEST_FACELETS" });
    await cubeConnection.sendCubeCommand({ type: "REQUEST_BATTERY" });
    note(`cube connected: ${cubeConnection.deviceName}`);
  } catch (error) {
    cubeStatus.textContent = String(error);
    cubeStatus.className = "bad";
    note(`cube connection failed: ${String(error)}`);
  }
  syncButtons();
}

function chooseMime(audio: boolean): string {
  const candidates = audio
    ? ["video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm", "video/mp4"]
    : ["video/webm;codecs=vp9", "video/webm;codecs=vp8", "video/webm", "video/mp4"];
  return candidates.find((type) => MediaRecorder.isTypeSupported(type)) ?? "";
}

function startCapture(): void {
  if (!stream) return;
  if ($<HTMLInputElement>("audio").checked) ensureAudioContext();
  chunks = [];
  videoBlob = null;
  cubeEvents = [];
  markers = [];
  startPerfMs = null;
  stopPerfMs = null;
  captureStartedAt = null;
  lastGyroMs = -Infinity;
  captureId = $<HTMLInputElement>("sessionId").value.trim() || makeId();
  const mimeType = chooseMime($<HTMLInputElement>("audio").checked);
  if (!mimeType) {
    note("no supported MediaRecorder format");
    return;
  }
  videoExtension = mimeType.includes("mp4") ? "mp4" : "webm";
  recorder = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 12_000_000 });
  recorder.ondataavailable = (event) => {
    if (event.data.size) chunks.push(event.data);
  };
  recorder.onstart = () => {
    startPerfMs = performance.now();
    captureStartedAt = new Date().toISOString();
    recordStatus.textContent = "recording";
    recordStatus.className = "ok";
    note("recording started");
    playBeep();
    addMarker("audio_beep", "start");
    timer = window.setInterval(() => {
      if (startPerfMs !== null) elapsedLabel.textContent = `${((performance.now() - startPerfMs) / 1000).toFixed(1)}s`;
    }, 100);
    syncButtons();
  };
  recorder.onstop = () => {
    stopPerfMs = performance.now();
    videoBlob = new Blob(chunks, { type: mimeType });
    recordStatus.textContent = "stopped";
    recordStatus.className = "warn";
    note(`recording stopped (${(videoBlob.size / 1024 / 1024).toFixed(1)} MiB)`);
    if (timer !== null) window.clearInterval(timer);
    timer = null;
    syncButtons();
  };
  recorder.start(1000);
  recordStatus.textContent = "starting";
  recordStatus.className = "warn";
  syncButtons();
}

function stopCapture(): void {
  if (recorder?.state === "recording") recorder.stop();
}

function buildDoc(): CaptureDoc {
  const settings = stream?.getVideoTracks()[0]?.getSettings() ?? null;
  const videoSettings = settings
    ? {
        width: settings.width,
        height: settings.height,
        frameRate: settings.frameRate,
        facingMode: settings.facingMode,
      }
    : null;
  return {
    schema: "cube-idm/capture/v1",
    captureId,
    startedAt: captureStartedAt ?? new Date().toISOString(),
    recording: {
      startPerfMs,
      stopPerfMs,
      durationMs: startPerfMs !== null && stopPerfMs !== null ? stopPerfMs - startPerfMs : null,
      fileName: videoBlob ? `${safeName(captureId)}.${videoExtension}` : null,
      mimeType: recorder?.mimeType ?? null,
      video: videoSettings,
    },
    cube: {
      deviceName: cubeConnection?.deviceName ?? null,
      hardware,
      initialFacelets,
      lastFacelets,
      events: cubeEvents,
    },
    session: {
      sessionId: $<HTMLInputElement>("sessionId").value.trim() || captureId,
      cuberId: $<HTMLInputElement>("cuberId").value.trim(),
      cubeModel: $<HTMLInputElement>("cubeModel").value.trim(),
      lighting: $<HTMLInputElement>("lighting").value.trim(),
      scramble: $<HTMLInputElement>("scramble").value.trim(),
      camera: $<HTMLSelectElement>("cameraKind").value,
      solvedEndpoint: $<HTMLInputElement>("solved").checked,
      consent: $<HTMLInputElement>("consent").checked,
    },
    markers,
  };
}

function download(blob: Blob, name: string): void {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  window.setTimeout(() => URL.revokeObjectURL(url), 1500);
}

function saveJson(): void {
  const doc = buildDoc();
  const name = `${safeName(captureId)}.capture.json`;
  download(new Blob([JSON.stringify(doc, null, 2)], { type: "application/json" }), name);
  note(`saved ${name}`);
}

function saveVideo(): void {
  if (!videoBlob) return;
  const name = `${safeName(captureId)}.${videoExtension}`;
  download(videoBlob, name);
  note(`saved ${name}`);
}

cameraButton.addEventListener("click", () => void connectCamera());
cubeButton.addEventListener("click", () => void connectCube());
startButton.addEventListener("click", startCapture);
stopButton.addEventListener("click", stopCapture);
markerButton.addEventListener("click", () => addMarker("manual"));
saveJsonButton.addEventListener("click", saveJson);
saveVideoButton.addEventListener("click", saveVideo);
syncButtons();

