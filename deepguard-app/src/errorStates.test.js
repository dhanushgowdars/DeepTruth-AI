// Frontend behaviour around backend failures. The backend is mocked: these
// tests say nothing about real model inference.
import React from "react";
import { render, screen, fireEvent } from "@testing-library/react";
import "@testing-library/jest-dom";

import ImageDetectionPage from "./pages/ImageDetectionPage";
import AudioDetectionPage from "./pages/AudioDetectionPage";
import VideoDetectionPage from "./pages/VideoDetectionPage";

// The page layout needs the router, which is irrelevant here.
jest.mock("./components/DetectionPageLayout", () => ({ children }) => <div>{children}</div>);

const unavailable = { detail: { code: "model_unavailable", message: "The model is not installed." } };

const response = (status, body) => ({
  ok: status >= 200 && status < 300,
  status,
  headers: { get: () => "application/json" },
  json: async () => body,
  text: async () => JSON.stringify(body),
});

function analyze(container, name, type, button) {
  const input = container.querySelector('input[type="file"]');
  fireEvent.change(input, { target: { files: [new File(["x"], name, { type })] } });
  fireEvent.click(screen.getByRole("button", { name: button }));
}

const noVerdictShown = () =>
  expect(screen.queryByText(/^(real|fake|likely real|deepfake detected)$/i)).not.toBeInTheDocument();

const mockImage = (status, body) => {
  global.fetch = jest.fn(async (url) =>
    url.endsWith("/history") ? response(200, { recent: [] }) : response(status, body));
};

test.each([
  [503, unavailable, /model unavailable/i],
  [500, { detail: { code: "inference_failed", message: "No verdict was produced." } }, /no verdict was produced/i],
  [200, {}, /returned no score/i],
])("image: status %s shows an error and no verdict", async (status, body, message) => {
  mockImage(status, body);
  const { container } = render(<ImageDetectionPage />);
  analyze(container, "a.png", "image/png", "Analyze Image");
  expect(await screen.findByText(message)).toBeInTheDocument();
  noVerdictShown();
});

test("image: unreachable service is explained", async () => {
  global.fetch = jest.fn(async () => { throw new TypeError("Failed to fetch"); });
  jest.spyOn(console, "warn").mockImplementation(() => {});
  jest.spyOn(console, "error").mockImplementation(() => {});
  const { container } = render(<ImageDetectionPage />);
  analyze(container, "a.png", "image/png", "Analyze Image");
  expect(await screen.findByText(/could not reach the analysis service/i)).toBeInTheDocument();
});

const signal = { spectrogram_base64: "AAAA", segments: [{ start: 0, end: 0.2, score: 1 }] };

async function analyzeAudio(model) {
  global.fetch = jest.fn(async () => response(200, { file_name: "a.wav", analysis: { model, signal } }));
  const view = render(<AudioDetectionPage />);
  analyze(view.container, "a.wav", "audio/wav", "Analyze Audio");
  await screen.findByAltText("Spectrogram");
  expect(screen.getByText("Largest Spectral Change")).toBeInTheDocument();
  return view;
}

test.each([
  ["unavailable", /no verdict: model unavailable/i],
  ["not_run", /no verdict: not classified/i],
  ["failed", /no verdict: inference failed/i],
])("audio: model %s means no verdict, but measurements stay", async (status, title) => {
  await analyzeAudio({ status, verdict: null, prob_fake: null, message: "Reason." });
  expect(screen.getByText(title)).toBeInTheDocument();
  expect(screen.queryByText(/model prediction:|fake probability/i)).not.toBeInTheDocument();
  noVerdictShown();
});

test("audio: a fake prediction shows the model score", async () => {
  await analyzeAudio({ status: "ok", verdict: "fake", prob_fake: 0.9, message: "An estimate." });
  expect(screen.getByText("Model prediction: Fake")).toBeInTheDocument();
  expect(screen.getByText("90%")).toBeInTheDocument();
  expect(screen.queryByText(/does not mean the recording is authentic/i)).not.toBeInTheDocument();
});

test("audio: a real prediction carries a warning", async () => {
  await analyzeAudio({ status: "ok", verdict: "real", prob_fake: 0.02, message: "An estimate." });
  expect(screen.getByText("Model prediction: Real")).toBeInTheDocument();
  expect(screen.getByText(/does not mean the recording is authentic/i)).toBeInTheDocument();
});

function mockXHR(status, body) {
  window.XMLHttpRequest = class {
    upload = {};
    open() {}
    abort() {}
    get responseText() {
      // browsers throw here when responseType is "json"
      throw new Error("InvalidStateError");
    }
    send() {
      setTimeout(() => {
        this.status = status;
        this.response = body;
        this.onload();
      });
    }
  };
}

test.each([
  [503, unavailable, /model unavailable/i],
  [500, null, /server returned an error \(500\)/i],
  [200, {}, /returned no score/i],
])("video: status %s shows an error and no verdict", async (status, body, message) => {
  jest.spyOn(console, "error").mockImplementation(() => {});
  mockXHR(status, body);
  const { container } = render(<VideoDetectionPage />);
  analyze(container, "a.mp4", "video/mp4", "Analyze Video");
  expect(await screen.findByText(message)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Analyze Video" })).toBeEnabled();
  noVerdictShown();
});

test("video: the backend verdict is shown, with no invented sub-scores", async () => {
  mockXHR(200, { prob_fake: 0.4, is_fake: true, threshold: 0.347, time_s: 1 });
  const { container } = render(<VideoDetectionPage />);
  analyze(container, "a.mp4", "video/mp4", "Analyze Video");
  expect(await screen.findByText("Fake")).toBeInTheDocument();
  expect(screen.getByText("40%")).toBeInTheDocument();
  expect(screen.getByText("Threshold: 35%")).toBeInTheDocument();
  expect(screen.queryByText(/lip sync|face replacement|temporal inconsistency/i)).not.toBeInTheDocument();
});
