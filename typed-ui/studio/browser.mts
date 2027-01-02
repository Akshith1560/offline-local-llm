import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { chromium, expect, type Page } from "@playwright/test";

// Requires a disposable, initially empty document index on loopback.
async function check(page: Page) {
  await page.goto("http://127.0.0.1:8000");
  const key = process.env.API_KEY || readFileSync(new URL("../../.free-cloud/api-key", import.meta.url), "utf8").trim();
  const byId = (id: string) => page.locator("#" + id);
  const click = (id: string) => byId(id).click();
  await byId("key").fill(key);
  await click("refresh");
  await expect(byId("status")).toContainText("Connected", {timeout: 60000});
  for (const theme of ["Dark", "Light", "System"]) {
    await click("theme");
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
  }
  await byId("memory").check();
  await byId("prompt").fill("Write a long story about a garden.");
  await click("send");
  const reply = page.locator(".assistant");
  await expect(reply).not.toBeEmpty({timeout: 90000});
  await click("stop");
  await expect(byId("send")).toBeEnabled();
  await expect(byId("stop")).toBeDisabled();
  await expect(byId("status")).toHaveText("Generation stopped.");
  assert.doesNotMatch(await reply.innerText(), /abort/i);
  await expect(page.locator("#threads button")).toHaveCount(0);
  await click("new");
  for (const [code, color] of [["AX-101","green"],["AX-102","blue"]]) {
    await byId("file").setInputFiles({
      name: code + ".txt", mimeType: "text/plain",
      buffer: Buffer.from("The garden project " + code + " has a " + color + " gate."),
    });
    await click("upload");
    await expect(byId("documents")).toContainText(code, {timeout: 60000});
  }
  await byId("rag").check();
  await byId("prompt").fill("Quote only the exact sentence about AX-102 followed by its bracketed source number.");
  await click("send");
  await expect(byId("status")).toContainText("Completed locally", {timeout: 180000});
  await page.locator("summary").click();
  await expect(page.locator(".source article").first()).toContainText("AX-102.txt");
  const answer = (await reply.innerText()).trim();
  assert.ok(answer.includes("[1]"), "Missing first-source citation");
  const normalized = answer.replaceAll("[1]", "").replace(/[*_"“”]/g, "").trim();
  assert.match(normalized, /^(?:The (?:exact )?sentence about AX-102 is:\s*)?The garden project AX-102 has a blue gate[.\s]*$/i);
  await page.reload();
  await expect(byId("memory")).toBeChecked();
  await expect(reply).toHaveText(answer);
  await byId("memory").uncheck();
  await page.reload();
  await expect(page.locator(".message")).toHaveCount(0);
  await page.setViewportSize({width: 375, height: 812});
  await click("menu");
  await expect(byId("close")).toBeInViewport();
  await click("close");
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  console.log("Studio browser checks passed");
}

const browser = await chromium.launch({executablePath: process.env.CHROMIUM_PATH});
try {
  await check(await browser.newPage({viewport: {width: 1440, height: 900}}));
} finally {
  await browser.close();
}
