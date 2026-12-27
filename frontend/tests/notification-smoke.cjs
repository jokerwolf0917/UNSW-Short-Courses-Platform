const { chromium } = require("playwright-core");
const assert = require("node:assert/strict");
const { randomUUID } = require("node:crypto");

(async () => {
  // Refuse to register accounts anywhere except the separate fixture server.
  const fixture = await fetch("http://127.0.0.1:18455/_test/fixture");
  assert.equal(fixture.ok && (await fixture.json()).synthetic_notification_smoke, true);
  const browser = await chromium.launch({
    executablePath: process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH || undefined,
    headless: true, args: ["--disable-dev-shm-usage"],
  });
  try {
    const username = "smoke-" + randomUUID();
    const password = "synthetic-local-test-password";
    let response = await fetch("http://127.0.0.1:18455/user/register", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({username,password})
    });
    assert.equal(response.status, 200);
    const page = await browser.newPage({ viewport: {width: 1440,height: 1000} });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto("http://127.0.0.1:18456/login");
    await page.getByLabel("Username").fill(username);
    await page.getByLabel("Password").fill(password);
    await page.getByRole("button",{name:"Login"}).click();
    await page.getByRole("link",{name:"Notifications"}).click({timeout:15000});
    await page.getByRole("heading",{name:"Notifications & Support"}).waitFor();
    await page.getByText("2 unread",{exact:true}).waitFor();
    await page.getByRole("button",{name:"Unread 2"}).click();
    await page.getByRole("button",{name:"Mark read",exact:true}).first().click();
    await page.getByText("1 unread",{exact:true}).waitFor();
    await page.getByRole("button",{name:"Mark all read"}).click();
    await page.getByText("0 unread",{exact:true}).waitFor();
    await page.getByText("No notifications match these filters.").waitFor();
    await page.getByRole("button",{name:"Read 4"}).click();
    await page.getByRole("button",{name:"Mark unread",exact:true}).first().click();
    await page.getByText("1 unread",{exact:true}).waitFor();
    await page.getByRole("button",{name:"All 4"}).click();
    await page.getByRole("searchbox",{name:"Search"}).fill("System update");
    await page.getByText("System update tonight at 23:00").waitFor();
    assert.equal(await page.locator(".nc-notification").count(),1);
    await page.getByRole("heading",{name:"Payment reminders"}).waitFor();
    await page.locator(".nc-deadline").first().waitFor();
    await page.getByLabel("Topic").selectOption("technical");
    await page.getByLabel("Message").fill("Synthetic support request from browser");
    await page.getByRole("button",{name:"Record request"}).click();
    await page.getByText("Request #1 recorded in your account.",{exact:true}).waitFor();
    await page.getByText("Synthetic support request from browser",{exact:true}).waitFor();
    await page.getByText("Support request #1 recorded",{exact:true}).waitFor();
    await page.reload();
    await page.getByText("Synthetic support request from browser",{exact:true}).waitFor();
    await page.setViewportSize({width:390,height:844});
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),true,
      "mobile notification route should not overflow horizontally");
    assert.equal(errors.length,0,errors.join("\n"));
    console.log("PASS: synthetic login, read/unread, mark all, search, real deadline, support receipt, persistence after reload, mobile layout; no page errors");
  } finally { await browser.close(); }
})().catch(error => {console.error(error);process.exitCode=1});
