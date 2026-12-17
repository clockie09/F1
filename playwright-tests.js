"use strict";

// Browser checks for Beyond The Grid and its two HTML reports.
// Start the local preview first, then run: node --test playwright-tests.js
// Override the preview address with BEYOND_GRID_URL if it uses another URL.

const assert = require("node:assert/strict");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { test } = require("node:test");
const { chromium } = require("playwright");

// Keep the app address configurable so the same checks can run against another preview server.
const APP_URL = process.env.BEYOND_GRID_URL || "http://127.0.0.1:8765/";
const VIEWPORT = { width: 1280, height: 900 };

let browser;

// Reuse one browser process, but create a separate page for each test.
test.before(async () => {
  // Node's test runner reports each test result; diagnostics below provide progress details.
  browser = await chromium.launch({ headless: true });
});

test.after(async () => {
  if (browser) {
    await browser.close();
  }
});

async function withPage(callback, options = {}) {
  // Always close the page, including when an assertion fails.
  const page = await browser.newPage({
    viewport: options.viewport || VIEWPORT
  });

  try {
    return await callback(page);
  } finally {
    await page.close();
  }
}

function contrastRatio(foreground, background) {
  // Convert CSS RGB channels to linear light before applying WCAG relative luminance.
  function luminance(color) {
    const channels = color.match(/[\d.]+/g).slice(0, 3).map(Number);
    const linear = channels.map(channel => {
      const value = channel / 255;
      return value <= 0.04045
        ? value / 12.92
        : ((value + 0.055) / 1.055) ** 2.4;
    });

    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2];
  }

  const values = [luminance(foreground), luminance(background)]
    .sort((left, right) => right - left);
  return (values[0] + 0.05) / (values[1] + 0.05);
}

function logStep(context, message) {
  context.diagnostic(`[check] ${message}`);
}

// Check each section's rendered content, including confirmed drivers and scheduled races.
test("dashboard sections render their expected content", async context => {
  await withPage(async page => {
    logStep(context, "Opening the app and checking its title");
    await page.goto(APP_URL);
    assert.equal(await page.title(), "Beyond the Grid");

    await page.getByRole("button", { name: "F1 news" }).click();
    const newsCount = await page.locator("#content .content-card").count();
    assert.equal(newsCount, 6);
    logStep(context, `F1 news section rendered ${newsCount} cards`);

    await page.getByRole("button", { name: "Drivers" }).click();
    await page.locator("#content .driver-photo").evaluate(image => image.decode());
    const drivers = await page.evaluate(() => {
      const card = document.querySelector("#content .content-card");
      const image = card?.querySelector("img");
      return {
        count: document.querySelectorAll("#content .content-card").length,
        name: card?.querySelector("h2")?.textContent,
        imageAlt: image?.alt,
        imageLoaded: Boolean(image?.complete && image.naturalWidth > 0),
        confirmationLink: card?.querySelector('a[href*="redbullracing.com"]')?.href,
        photoCredit: card?.querySelector('a[href*="commons.wikimedia.org"]')?.textContent,
        incompleteNotice: document.querySelector("#content")?.textContent
      };
    });
    assert.equal(drivers.count, 1);
    assert.equal(drivers.name, "Max Verstappen");
    assert.match(drivers.imageAlt, /Max Verstappen/);
    assert.equal(drivers.imageLoaded, true);
    assert.match(drivers.confirmationLink, /max-verstappen-signs-contract-extension/);
    assert.equal(drivers.photoCredit, "Steffen Prößdorf");
    assert.match(drivers.incompleteNotice, /section is incomplete/);
    logStep(context, `Drivers section rendered ${drivers.count} officially confirmed 2027 profile`);

    await page.getByRole("button", { name: "Circuit notes" }).click();
    const circuitCopy = await page.locator("#content").innerText();
    assert.match(circuitCopy, /Every corner tells a story/);
    assert.match(circuitCopy, /heavy braking zones/);

    await page.getByRole("button", { name: "2027 calendar" }).click();
    const calendar = await page.evaluate(() => {
      const cards = [...document.querySelectorAll("#content .content-card")];
      return {
        count: cards.length,
        firstRace: cards[0]?.querySelector("h2")?.textContent,
        lastRace: cards.at(-1)?.querySelector("h2")?.textContent,
        everyCardHasEventLink: cards.every(card => {
          const link = card.querySelector("a[href]");
          const title = card.querySelector("h2")?.textContent;
          return link?.getAttribute("aria-label") === `Event details: ${title}`;
        })
      };
    });

    assert.equal(calendar.count, 24);
    assert.equal(calendar.firstRace, "Bahrain Grand Prix");
    assert.equal(calendar.lastRace, "Abu Dhabi Grand Prix");
    assert.equal(calendar.everyCardHasEventLink, true);
    logStep(context, `Calendar rendered ${calendar.count} linked race cards`);
  });
});

// Exercise the actual keyboard controls and inspect accessible names, states, and contrast.
test("navigation works with a keyboard and exposes accessible states", async context => {
  await withPage(async page => {
    await page.goto(APP_URL);

    const driversButton = page.locator('button[data-section="drivers"]');
    await driversButton.focus();
    await page.keyboard.press("Enter");
    assert.equal(await driversButton.getAttribute("aria-pressed"), "true");
    assert.equal(await page.locator("#content .content-card").count(), 1);
    logStep(context, "Enter selected the drivers section");

    const circuitButton = page.locator('button[data-section="circuit"]');
    await circuitButton.focus();
    await page.keyboard.press("Space");
    assert.equal(await circuitButton.getAttribute("aria-pressed"), "true");
    logStep(context, "Space selected the circuit-notes section");

    // Return to the calendar so its links and card backgrounds can be checked.
    const calendarButton = page.locator('button[data-section="calendar"]');
    await calendarButton.focus();
    await page.keyboard.press("Enter");

    const accessibility = await page.evaluate(() => {
      const links = [...document.querySelectorAll("a")];
      const cardLinks = [...document.querySelectorAll("#content .content-card a")];
      const buttons = [...document.querySelectorAll('nav[aria-label="Dashboard sections"] button')];

      return {
        language: document.documentElement.lang,
        mainLandmark: Boolean(document.querySelector("main")),
        namedNavigation: Boolean(document.querySelector('nav[aria-label="Dashboard sections"]')),
        oneMainHeading: document.querySelectorAll("h1").length === 1,
        politeLiveRegion: document.querySelector("#content")?.getAttribute("aria-live"),
        allButtonsNamedAndPressed: buttons.length === 4
          && buttons.every(button => button.textContent.trim() && button.hasAttribute("aria-pressed")),
        cardLinksHaveContext: cardLinks.every(link => {
          const title = link.closest("article")?.querySelector("h2")?.textContent;
          return link.getAttribute("aria-label") === `Event details: ${title}`;
        }),
        linksNamedAndSafe: links.every(link => link.textContent.trim()
          && (link.target !== "_blank" || link.rel.includes("noopener"))),
        keyboardFocusVisible: document
          .querySelector('button[data-section="calendar"]')
          .matches(":focus-visible")
      };
    });

    assert.equal(accessibility.language, "en");
    assert.equal(accessibility.mainLandmark, true);
    assert.equal(accessibility.namedNavigation, true);
    assert.equal(accessibility.oneMainHeading, true);
    assert.equal(accessibility.politeLiveRegion, "polite");
    assert.equal(accessibility.allButtonsNamedAndPressed, true);
    assert.equal(accessibility.cardLinksHaveContext, true);
    assert.equal(accessibility.linksNamedAndSafe, true);
    assert.equal(accessibility.keyboardFocusVisible, true);
    logStep(context, "Landmarks, control states, link names, and keyboard focus passed");

    // Hover a different tab to measure the hovered style separately from the selected style.
    await page.locator('button[data-section="drivers"]').hover();
    const contrast = await page.evaluate(() => {
      const link = document.querySelector("#content .content-card a");
      const selectedButton = document.querySelector('nav button[aria-pressed="true"]');
      const hoveredButton = document.querySelector('nav button[data-section="drivers"]');
      return {
        cardLink: {
          foreground: getComputedStyle(link).color,
          background: getComputedStyle(link.closest(".card")).backgroundColor
        },
        selectedButton: {
          foreground: getComputedStyle(selectedButton).color,
          background: getComputedStyle(selectedButton).backgroundColor
        },
        hoveredButton: {
          foreground: getComputedStyle(hoveredButton).color,
          background: getComputedStyle(hoveredButton).backgroundColor
        }
      };
    });

    const linkRatio = contrastRatio(contrast.cardLink.foreground, contrast.cardLink.background);
    const selectedRatio = contrastRatio(
      contrast.selectedButton.foreground,
      contrast.selectedButton.background
    );
    const hoveredRatio = contrastRatio(
      contrast.hoveredButton.foreground,
      contrast.hoveredButton.background
    );
    assert.ok(
      linkRatio >= 4.5,
      "Card link text should meet the WCAG AA 4.5:1 contrast threshold"
    );
    assert.ok(
      selectedRatio >= 4.5,
      "Selected button text should meet the WCAG AA 4.5:1 contrast threshold"
    );
    assert.ok(
      hoveredRatio >= 4.5,
      "Hovered button text should meet the WCAG AA 4.5:1 contrast threshold"
    );
    logStep(
      context,
      `Sampled contrast ratios: links ${linkRatio.toFixed(2)}:1, selected ${selectedRatio.toFixed(2)}:1, hovered ${hoveredRatio.toFixed(2)}:1`
    );
  });
});

// Check the smallest tested layout and confirm local images and preview metadata are served.
test("the app reflows at 320 pixels and serves its Formula One car background", async context => {
  await withPage(async page => {
    await page.goto(APP_URL);
    await page.setViewportSize({ width: 320, height: 800 });

    const documentWidth = await page.evaluate(() => document.documentElement.scrollWidth);
    assert.ok(documentWidth <= 320, `Expected no horizontal overflow, got ${documentWidth}px`);
    logStep(context, `320px viewport reflow passed (document width: ${documentWidth}px)`);

    const assets = await page.evaluate(async () => {
      const names = ["formula1-car.jpg", "max-verstappen.jpg"];
      const results = await Promise.all(names.map(async name => {
        const response = await fetch(name);
        return {
          name,
          status: response.status,
          contentType: response.headers.get("content-type"),
          bytes: (await response.arrayBuffer()).byteLength
        };
      }));
      const versionResponse = await fetch("__version", { cache: "no-store" });
      return {
        results,
        previewVersionStatus: versionResponse.status,
        previewVersion: await versionResponse.json()
      };
    });

    for (const asset of assets.results) {
      assert.equal(asset.status, 200, `${asset.name} should be served`);
      assert.match(asset.contentType, /image\/jpeg/);
      assert.ok(asset.bytes > 0);
    }
    assert.equal(assets.previewVersionStatus, 200);
    assert.ok(assets.previewVersion.version);
    logStep(
      context,
      `Both local JPEGs and preview version endpoint loaded (${assets.results.map(asset => `${asset.name}: ${asset.bytes} bytes`).join(", ")})`
    );
  });
});

// These reports are opened from disk because the local preview serves only the generated app folder.
for (const report of [
  {
    file: "test-report.html",
    title: "Beyond The Grid - Test Results",
    requiresSkipLink: true
  },
  {
    file: "accessibility-report.html",
    title: "Beyond The Grid - Accessibility Review",
    requiresSkipLink: true
  }
]) {
  test(`${report.file} opens as a responsive, structured HTML report`, async context => {
    const reportUrl = pathToFileURL(path.resolve(__dirname, report.file)).href;

    await withPage(async page => {
      await page.goto(reportUrl);

      // Check the document structure before checking that it still fits a narrow viewport.
      const structure = await page.evaluate(() => ({
        title: document.title,
        language: document.documentElement.lang,
        hasMain: Boolean(document.querySelector("main")),
        hasCaptionedTable: Boolean(document.querySelector("table caption")),
        hasSkipLink: Boolean(document.querySelector('a.skip-link[href="#main"]'))
      }));

      assert.equal(structure.title, report.title);
      assert.equal(structure.language, "en");
      assert.equal(structure.hasMain, true);
      assert.equal(structure.hasCaptionedTable, true);
      assert.equal(structure.hasSkipLink, report.requiresSkipLink);

      await page.setViewportSize({ width: 320, height: 800 });
      const documentWidth = await page.evaluate(() => document.documentElement.scrollWidth);
      assert.ok(documentWidth <= 320, `Expected no horizontal overflow, got ${documentWidth}px`);
      logStep(context, `${report.file} structure and 320px reflow passed`);
    });
  });
}
