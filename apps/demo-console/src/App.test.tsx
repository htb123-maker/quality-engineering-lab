import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";
import { sampleEvidence } from "./test/fixture";

function stubSuccessfulFetch() {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => sampleEvidence,
    }),
  );
}

describe("demo console", () => {
  beforeEach(() => {
    window.history.replaceState(null, "", "/");
    stubSuccessfulFetch();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("loads the exported snapshot and renders overview evidence", async () => {
    render(<App />);

    expect(
      await screen.findByRole("heading", { name: "Quality Engineering Lab" }),
    ).toBeInTheDocument();
    expect(screen.getByText("942")).toBeInTheDocument();
    expect(screen.getByText("51")).toBeInTheDocument();
    expect(screen.getByText("13,304")).toBeInTheDocument();
    expect(screen.getByText("23 / 29 ms")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /项目 README/ })).toHaveAttribute(
      "target",
      "_blank",
    );
  });

  it("navigates across community app, quality, performance, and agent views", async () => {
    render(<App />);
    await screen.findByRole("heading", { name: "Quality Engineering Lab" });

    fireEvent.click(screen.getByRole("button", { name: "真实 App 验收" }));
    expect(
      screen.getByRole("heading", { name: "Tasks.org 真实发布版本验收" }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("15.16.1").length).toBeGreaterThan(0);
    expect(screen.getByAltText("保存后的真实业务任务与两条子任务。")).toHaveAttribute(
      "src",
      "data/community-app/screenshots/04-created-business-task.png",
    );

    fireEvent.click(screen.getByRole("button", { name: "测试与 CI" }));
    expect(
      screen.getByRole("heading", { name: "测试与 CI 证据" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Quality gates and governance")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "性能与响应" }));
    expect(screen.getByRole("heading", { name: "性能与响应" })).toBeInTheDocument();
    expect(screen.getAllByText("13,304").length).toBeGreaterThan(0);
    expect(screen.getByText("P95 / P99 延迟")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Agent 与边界" }));
    expect(screen.getByRole("heading", { name: "Agent 与证据边界" })).toBeInTheDocument();
    expect(screen.getByText("Week 32 确定性分诊基线")).toBeInTheDocument();
    expect(screen.getAllByText("BLOCKED").length).toBeGreaterThan(0);
  });

  it("shows a fail-closed error state when the snapshot cannot load", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: false,
        status: 503,
        json: async () => ({}),
      }),
    );

    render(<App />);

    expect(await screen.findByText("证据快照加载失败")).toBeInTheDocument();
    expect(screen.getByText("HTTP 503")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "重新加载" })).toBeInTheDocument();
  });
});
