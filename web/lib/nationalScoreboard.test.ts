import { describe, expect, it } from "vitest";
import { annualChanges, buyerPhrase, compact, latestPrice, marketTakeaways, monthlyPayment, oneIn, paymentShareLine, scoreboard, type ScoreSeries, type ScoreTile } from "./nationalScoreboard";

const month = (date: string, value: number) => ({ period_start: `${date}-01`, period_end: `${date}-28`, value });
const day = (date: string, value: number) => ({ period_start: date, period_end: date, value });
const empty: ScoreSeries = { rate: null, hpi: [], listings: [], priceCutShare: [], daysOnMarket: [], rentCpi: [], starts: [], newHomeSupply: [] };
const tile = (series: Partial<ScoreSeries>, id: string) => scoreboard({ ...empty, ...series }).find((t) => t.id === id);

describe("the national scoreboard", () => {
  it("drops a tile whose series is empty, and keeps reading order", () => {
    expect(scoreboard(empty)).toEqual([]);
    const ids = scoreboard({ ...empty, starts: [month("2026-09", 1_221_000)], listings: [month("2026-09", 1_161_615)] }).map((t) => t.id);
    expect(ids).toEqual(["listings", "starts"]);
  });

  it("compares a level with the same month a year earlier, never the nearest", () => {
    const listings = tile({ listings: [month("2025-09", 1_102_006), month("2026-09", 1_161_615)] }, "listings")!;
    expect(listings.value).toBe("1.16M");
    expect(listings.change).toBe("+5.4%");
    expect(listings.tone).toBe("easier");
    expect(listings.period).toBe("Sep 2026");
    const gap = tile({ listings: [month("2025-08", 1_000_000), month("2026-09", 1_161_615)] }, "listings")!;
    expect(gap.change).toBeNull();
    expect(gap.summary).toContain("No comparable reading a year earlier");
  });

  it("reads a fall in starts as harder and a cut share as neither", () => {
    expect(tile({ starts: [month("2025-09", 1_319_000), month("2026-09", 1_221_000)] }, "starts")).toMatchObject({ value: "1.22M/yr", change: "−7.4%", tone: "harder", direction: "down" });
    expect(tile({ priceCutShare: [month("2025-09", 35.1), month("2026-09", 35.0)] }, "cuts")).toMatchObject({ change: "−0.1 points", tone: "neutral" });
  });

  it("calls an unchanged figure flat, and speaks the change in words", () => {
    const supply = tile({ newHomeSupply: [month("2025-08", 8.5), month("2026-08", 8.5)] }, "supply")!;
    expect(supply).toMatchObject({ value: "8.5 months", change: "0.0 months", direction: "flat", tone: "flat" });
    const days = tile({ daysOnMarket: [month("2025-09", 62), month("2026-09", 61)] }, "days")!;
    expect(days.change).toBe("−1 day");
    expect(days.summary).toBe("Days on market: 61 days, Sep 2026. minus 1 day from a year earlier, harder for buyers and renters.");
  });

  it("shows rent and prices as annual changes, compared with the annual change a year before", () => {
    const rows = [month("2024-09", 100), month("2025-09", 104), month("2026-09", 106.08)];
    expect(annualChanges(rows).map((r) => r.value.toFixed(1))).toEqual(["4.0", "2.0"]);
    expect(tile({ rentCpi: rows }, "rent")).toMatchObject({ value: "+2.0%", change: "−2.0 points", tone: "easier" });
  });

  it("compares this week's rate with the survey week 52 weeks earlier", () => {
    const rate = tile({ rate: { metricId: "mortgage_rate_30y_weekly", readings: [day("2025-10-23", 6.19), day("2026-10-22", 6.32)] } }, "rate")!;
    expect(rate).toMatchObject({ value: "6.32%", change: "+0.13 points", tone: "harder", period: "Week of Oct 22, 2026" });
    const far = tile({ rate: { metricId: "mortgage_rate_30y_weekly", readings: [day("2025-10-10", 6.19), day("2026-10-22", 6.32)] } }, "rate")!;
    expect(far.change).toBeNull();
  });

  it("writes counts compactly", () => {
    expect(compact(1_161_615)).toBe("1.16M");
    expect(compact(407_028)).toBe("407K");
    expect(compact(61)).toBe("61");
  });

  it("says what the figures mean for buyers and renters, in everyday terms", () => {
    const tiles = scoreboard({
      ...empty,
      rate: { metricId: "mortgage_rate_30y_weekly", readings: [day("2025-10-23", 6.19), day("2026-10-22", 7.32)] },
      hpi: [month("2024-07", 100), month("2025-07", 102.7), month("2026-07", 105.37)],
      listings: [month("2025-09", 1_102_006), month("2026-09", 1_161_615)],
      daysOnMarket: [month("2025-09", 62), month("2026-09", 61)],
      priceCutShare: [month("2025-09", 35.1), month("2026-09", 35.0)],
      starts: [month("2025-09", 1_319_000), month("2026-09", 1_221_000)],
      newHomeSupply: [month("2025-08", 8.5), month("2026-08", 8.5)],
      rentCpi: [month("2024-09", 100), month("2025-09", 103.4), month("2026-09", 106.3)],
    });
    expect(marketTakeaways(tiles, 410_700)).toEqual([
      { id: "rate", headline: "Borrowing costs more", detail: "A typical 30-year mortgage rate is 7.32%, against 6.19% a year ago. On a typical new home ($410,700, with 20% down), that is about $250 more a month." },
      { id: "choice", headline: "More homes to choose from", detail: "5.4% more homes are for sale than a year ago. A typical home sells in 61 days, and about 1 in 3 listings has had its price cut." },
      { id: "prices", headline: "Prices still rising", detail: "Prices of the same homes rose 2.6% over the past year, slower than the 2.7% the year before." },
      { id: "rent", headline: "Rent increases easing", detail: "Rents rose 2.8% over the past year, against 3.4% the year before." },
      { id: "building", headline: "Fewer homes being built", detail: "Construction began on 7.4% fewer homes than a year ago. Unsold new homes would take 8.5 months to sell at today's pace, more than the roughly six months usually read as balanced." },
    ]);
    expect(marketTakeaways(tiles)[0].detail).toBe("A typical 30-year mortgage rate is 7.32%, against 6.19% a year ago.");
    expect(marketTakeaways(scoreboard({ ...empty, listings: [month("2026-09", 1_161_615)] }))).toEqual([]);
    const alike = marketTakeaways(scoreboard({ ...empty, hpi: [month("2024-07", 100), month("2025-07", 102.64), month("2026-07", 105.29)] }));
    expect(alike[0].detail).toBe("Prices of the same homes rose 2.6% over the past year, about as fast as the year before.");
  });

  it("prices a rate change as a monthly payment", () => {
    expect(Math.round(monthlyPayment(400_000, 7.32))).toBe(2748);
    expect(Math.round(monthlyPayment(400_000, 6.19))).toBe(2447);
    expect(latestPrice([month("2026-01", 408_500), month("2026-04", 410_700)])).toBe(410_700);
    expect(latestPrice(undefined)).toBeNull();
    expect(oneIn(35)).toBe("about 1 in 3");
    expect(oneIn(12)).toBe("about 1 in 8");
  });

  it("never explains or predicts", () => {
    const tiles = scoreboard({ ...empty, rate: { metricId: "mortgage_rate_30y", readings: [month("2025-09", 6), month("2026-09", 7)] }, starts: [month("2025-09", 1), month("2026-09", 2)] });
    for (const t of marketTakeaways(tiles)) expect(`${t.headline} ${t.detail}`).not.toMatch(/because|due to|driven|will|expect|likely/i);
  });
});

describe("the scoreboard's 2026-11-05 additions", () => {
  const quarter = (date: string, value: number) => ({ period_start: date, period_end: date, value });
  const year = (y: number, value: number) => ({ period_start: `${y}-01-01`, period_end: `${y}-12-31`, value });

  it("labels quarterly figures by quarter and compares them with the same quarter a year earlier", () => {
    const vacancy = tile({ rentalVacancy: [quarter("2025-07-01", 7.1), quarter("2026-04-01", 7.3), quarter("2026-07-01", 7.6)] }, "vacancy")!;
    expect(vacancy.period).toBe("Q3 2026");
    expect(vacancy.value).toBe("7.6%");
    expect(vacancy.change).toBe("+0.5 points");
    // More empty rentals is easier for a renter.
    expect(vacancy.tone).toBe("easier");
  });

  it("gives sales, homeownership and delinquencies no tone: they are context, not easier or harder", () => {
    const series = {
      newHomeSales: [month("2025-09", 714_000), month("2026-09", 676_000)],
      homeownership: [quarter("2025-07-01", 65.3), quarter("2026-07-01", 65.5)],
      delinquency: [quarter("2025-04-01", 1.78), quarter("2026-04-01", 1.86)],
    };
    for (const id of ["sales", "ownership", "delinquency"]) expect(tile(series, id)!.tone).toBe("neutral");
    expect(tile(series, "delinquency")!.change).toBe("+0.08 points");
    expect(tile(series, "sales")!.value).toBe("676K/yr");
  });

  it("prices affordability as the payment's share of the previous year's income", () => {
    const series: Partial<ScoreSeries> = {
      rate: { metricId: "mortgage_rate_30y_weekly", readings: [day("2025-10-28", 6.17), day("2026-10-29", 7.18)] },
      newHomePrice: [quarter("2025-07-01", 400_000), quarter("2026-07-01", 393_300)],
      income: [year(2024, 83_160), year(2025, 87_460)],
    };
    const afford = tile(series, "afford")!;
    // Today: 2026's rate and price against 2025's income.
    const now = (monthlyPayment(393_300 * 0.8, 7.18) / (87_460 / 12)) * 100;
    expect(afford.now).toBeCloseTo(now, 6);
    // A year ago: that week's rate and quarter's price against 2024's income.
    const then = (monthlyPayment(400_000 * 0.8, 6.17) / (83_160 / 12)) * 100;
    expect(afford.then).toBeCloseTo(then, 6);
    expect(afford.value).toBe(`${now.toFixed(0)}%`);
    // Worked out here, not the income survey whose id it borrows (critique 2026-12-03).
    expect(afford.kind).toBe("calculated");
    expect(afford.source.name).toBe("Freddie Mac, Census");
    expect(afford.tone).toBe(now - then >= 0.5 ? "harder" : now - then <= -0.5 ? "easier" : "flat");
  });

  it("leaves affordability out without an income to set the payment against", () => {
    expect(tile({ rate: { metricId: "mortgage_rate_30y_weekly", readings: [day("2026-10-29", 7.18)] }, newHomePrice: [quarter("2026-07-01", 393_300)] }, "afford")).toBeUndefined();
  });

  it("writes a takeaway for each, naming the period it describes", () => {
    const tiles = scoreboard({
      ...empty,
      rentalVacancy: [quarter("2025-07-01", 7.1), quarter("2026-07-01", 7.6)],
      newHomeSales: [month("2025-09", 714_000), month("2026-09", 676_000)],
      homeownership: [quarter("2025-07-01", 65.3), quarter("2026-07-01", 65.5)],
      delinquency: [quarter("2025-04-01", 1.78), quarter("2026-04-01", 1.86)],
    });
    const told = new Map(marketTakeaways(tiles).map((t) => [t.id, t]));
    expect(told.get("vacancy")).toMatchObject({ headline: "More empty rentals" });
    expect(told.get("vacancy")!.detail).toContain("Q3 2026");
    expect(told.get("sales")).toMatchObject({ headline: "Fewer new homes selling" });
    expect(told.get("ownership")).toMatchObject({ headline: "Homeownership up" });
    expect(told.get("delinquency")).toMatchObject({ headline: "More owners behind on payments" });
    expect(told.get("delinquency")!.detail).toContain("Q2 2026");
  });
});

describe("buyerPhrase", () => {
  const at = (id: string, direction: ScoreTile["direction"], label = "New-home supply") => ({ id, direction, label }) as ScoreTile;
  it("says what moved in a buyer's words, by direction", () => {
    expect(buyerPhrase(at("supply", "down"))).toBe("fewer unsold new homes");
    expect(buyerPhrase(at("rent", "down"))).toBe("rents rising more slowly");
    expect(buyerPhrase(at("rate", "up"))).toBe("higher mortgage rates");
  });
  it("falls back to the label without a phrase or a direction", () => {
    expect(buyerPhrase(at("supply", "flat"))).toBe("new-home supply");
    expect(buyerPhrase(at("ownership", "up", "Homeownership"))).toBe("homeownership");
  });
});

describe("paymentShareLine", () => {
  const t = (id: string, now: number, then: number, direction: ScoreTile["direction"], change: string | null) =>
    ({ id, now, then, direction, change }) as unknown as ScoreTile;
  it("names rising incomes when the payment's share holds (critique 2026-12-03, N2)", () => {
    expect(paymentShareLine([t("afford", 29.2, 28.8, "flat", "No change"), t("income", 87460, 83160, "up", "+5.2%")]))
      .toBe("Household incomes rose 5.2%, so the payment still takes about 29% of a typical household's income, as it did a year ago.");
  });
  it("gives both years when the share moved, and nothing without the figure", () => {
    expect(paymentShareLine([t("afford", 31.4, 28.6, "up", "+2.8 points")]))
      .toBe("The payment takes 31% of a typical household's income, against 29% a year ago.");
    expect(paymentShareLine([t("rate", 7, 6, "up", "+1")])).toBeNull();
  });
});
