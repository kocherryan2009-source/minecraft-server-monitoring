"use client";

import {
  CandlestickSeries,
  createChart,
  HistogramSeries,
  type IChartApi,
  type ISeriesApi,
  LineSeries,
} from "lightweight-charts";
import { useEffect, useMemo, useRef, useState } from "react";

import { directionClass } from "@/components/ui";
import { formatDate, formatPercent, formatPrice, formatVolume, priceDigits } from "@/lib/format";
import type { AssetClass, Bar } from "@/lib/types";

export type ChartStyle = "candles" | "line";

// Canvas drawing cannot read CSS classes; these match the tokens in globals.css.
const COLORS = {
  surface: "#121417",
  text: "#838b94",
  grid: "#1c1f24",
  border: "#24282d",
  crosshair: "#5a626b",
  label: "#2b3036",
  up: "#12a67a",
  down: "#e5484d",
  line: "#eceef0",
  volume: "#3f464e",
};

export function PriceChart({
  bars,
  assetClass,
  style,
  height,
}: {
  bars: Bar[];
  assetClass: AssetClass;
  style: ChartStyle;
  height: number;
}) {
  const container = useRef<HTMLDivElement>(null);
  const chart = useRef<IChartApi | null>(null);
  const [hoveredDate, setHoveredDate] = useState<string | null>(null);

  const indexByDate = useMemo(() => new Map(bars.map((bar, i) => [bar.date, i])), [bars]);
  const hasVolume = bars.some((bar) => bar.volume !== null);
  const lastClose = bars.at(-1)?.close ?? 1;
  const digits = priceDigits(lastClose, assetClass);

  useEffect(() => {
    const instance = createChart(container.current!, {
      autoSize: true,
      layout: {
        background: { color: COLORS.surface },
        textColor: COLORS.text,
        fontFamily: "'IBM Plex Sans Variable', 'Segoe UI', sans-serif",
        fontSize: 11,
        panes: { separatorColor: COLORS.border, enableResize: false },
      },
      // Otherwise the date axis follows the browser language and not the language of the app.
      localization: { locale: "en-GB" },
      grid: { vertLines: { visible: false }, horzLines: { color: COLORS.grid } },
      rightPriceScale: { borderVisible: false, entireTextOnly: true },
      timeScale: { borderColor: COLORS.border, fixLeftEdge: true, fixRightEdge: true },
      crosshair: {
        mode: 0,
        vertLine: { color: COLORS.crosshair, labelBackgroundColor: COLORS.label },
        horzLine: { color: COLORS.crosshair, labelBackgroundColor: COLORS.label },
      },
      // Let the page scroll when the pointer is over the chart; Ctrl + wheel or pinch zooms.
      handleScroll: { mouseWheel: false, vertTouchDrag: false },
      handleScale: { mouseWheel: false },
    });
    instance.subscribeCrosshairMove((event) => {
      setHoveredDate(event.time ? String(event.time) : null);
    });
    chart.current = instance;
    return () => {
      chart.current = null;
      instance.remove();
    };
  }, []);

  useEffect(() => {
    const instance = chart.current;
    if (!instance || bars.length === 0) return;
    const priceFormat = {
      type: "custom" as const,
      minMove: 10 ** -digits,
      formatter: (price: number) =>
        price.toLocaleString("en-US", {
          minimumFractionDigits: digits,
          maximumFractionDigits: digits,
        }),
    };
    const added: ISeriesApi<"Candlestick" | "Line" | "Histogram">[] = [];

    if (style === "candles") {
      // Rising candles are hollow, so direction does not depend on colour alone.
      const series = instance.addSeries(CandlestickSeries, {
        upColor: COLORS.surface,
        borderUpColor: COLORS.up,
        wickUpColor: COLORS.up,
        downColor: COLORS.down,
        borderDownColor: COLORS.down,
        wickDownColor: COLORS.down,
        priceLineVisible: false,
        priceFormat,
      });
      series.setData(bars.map(({ date, open, high, low, close }) => ({ time: date, open, high, low, close })));
      added.push(series);
    } else {
      const series = instance.addSeries(LineSeries, {
        color: COLORS.line,
        lineWidth: 2,
        priceLineVisible: false,
        priceFormat,
      });
      series.setData(bars.map((bar) => ({ time: bar.date, value: bar.close })));
      added.push(series);
    }

    if (hasVolume) {
      const volume = instance.addSeries(
        HistogramSeries,
        {
          color: COLORS.volume,
          priceLineVisible: false,
          lastValueVisible: false,
          priceFormat: { type: "volume" },
        },
        1,
      );
      volume.setData(
        bars.map((bar) =>
          bar.volume === null ? { time: bar.date } : { time: bar.date, value: bar.volume },
        ),
      );
      added.push(volume);
      const [pricePane, volumePane] = instance.panes();
      pricePane?.setStretchFactor(4);
      volumePane?.setStretchFactor(1);
    }
    instance.timeScale().fitContent();

    return () => {
      // The chart itself may already be gone when the component unmounts.
      if (chart.current) added.forEach((series) => instance.removeSeries(series));
    };
  }, [bars, style, digits, hasVolume]);

  // Zoom with Ctrl + wheel. The library has no option for a modifier key.
  useEffect(() => {
    const element = container.current!;
    function zoom(event: WheelEvent) {
      const timeScale = chart.current?.timeScale();
      const range = timeScale?.getVisibleLogicalRange();
      if (!timeScale || !range || !(event.ctrlKey || event.metaKey)) return;
      event.preventDefault();
      const change = (range.to - range.from) * (event.deltaY > 0 ? 0.1 : -0.1);
      if (range.to - range.from + 2 * change < 10 && change < 0) return;
      timeScale.setVisibleLogicalRange({ from: range.from - change, to: range.to + change });
    }
    element.addEventListener("wheel", zoom, { passive: false });
    return () => element.removeEventListener("wheel", zoom);
  }, []);

  const index = (hoveredDate ? indexByDate.get(hoveredDate) : undefined) ?? bars.length - 1;
  const bar = bars[index];
  const previous = bars[index - 1];
  const change = bar && previous ? (bar.close / previous.close - 1) * 100 : null;

  return (
    <div>
      <dl className="text-ink-3 flex min-h-5 flex-wrap gap-x-4 gap-y-1 px-4 pt-3 text-xs">
        {bar && (
          <>
            <Reading label="Date" value={formatDate(bar.date)} />
            <Reading label="Open" value={formatPrice(bar.open, assetClass)} />
            <Reading label="High" value={formatPrice(bar.high, assetClass)} />
            <Reading label="Low" value={formatPrice(bar.low, assetClass)} />
            <Reading label="Close" value={formatPrice(bar.close, assetClass)} />
            {change !== null && (
              <Reading
                label="Change"
                value={formatPercent(change)}
                className={directionClass(change)}
              />
            )}
            {bar.volume !== null && <Reading label="Volume" value={formatVolume(bar.volume)} />}
          </>
        )}
      </dl>
      <div
        ref={container}
        style={{ height }}
        role="img"
        aria-label={
          bar
            ? `Price chart from ${formatDate(bars[0]!.date)} to ${formatDate(bars.at(-1)!.date)}`
            : "Price chart"
        }
      />
    </div>
  );
}

function Reading({
  label,
  value,
  className = "text-ink",
}: {
  label: string;
  value: string;
  className?: string;
}) {
  return (
    <div className="flex gap-1.5">
      <dt>{label}</dt>
      <dd className={className}>{value}</dd>
    </div>
  );
}
