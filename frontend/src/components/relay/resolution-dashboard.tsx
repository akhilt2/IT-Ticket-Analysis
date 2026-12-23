"use client";

import { useEffect, useState } from "react";
import { RiRefreshLine } from "@remixicon/react";
import {
  SegmentedControl,
  SegmentedControlItem,
} from "@/components/base/segmented-control/segmented-control";
import {
  Table,
  TableBody,
  TableCell,
  TableColumn,
  TableHeader,
  TableRow,
} from "@/components/base/table/table";
import { DirectionProvider } from "@/components/foundations/direction/direction";
import { Button } from "@/components/ui/button";
import { api, ApiError, type Metrics } from "@/lib/api";

function duration(seconds: number | null) {
  if (seconds === null) return "—";
  if (seconds > 0 && seconds < 1) return "<1 sec";
  if (seconds < 60) return seconds.toFixed(1) + " sec";
  return (seconds / 60).toFixed(1) + " min";
}

export function ResolutionDashboard({
  token,
  simulated,
  onCohortChange,
  onSessionExpired,
}: {
  token: string;
  simulated: boolean;
  onCohortChange: (simulated: boolean) => void;
  onSessionExpired: (error: ApiError) => void;
}) {
  const [attempt, setAttempt] = useState(0);
  const [metrics, setMetrics] = useState<Metrics | null>(null);
  const [error, setError] = useState("");
  const current = metrics?.simulated === simulated ? metrics : null;

  useEffect(() => {
    const request = new AbortController();
    api<Metrics>(
      "/api/v1/metrics?simulated=" + simulated,
      token,
      undefined,
      request.signal,
    )
      .then((data) => {
        if (request.signal.aborted) return;
        if (data.simulated !== simulated) {
          setError(
            "The server returned a different outcome cohort. Refresh metrics to try again.",
          );
          return;
        }
        setMetrics(data);
      })
      .catch((cause: unknown) => {
        if (request.signal.aborted) return;
        if (cause instanceof ApiError && cause.status === 401)
          onSessionExpired(cause);
        else
          setError(
            cause instanceof Error ? cause.message : "Metrics could not load.",
          );
      });
    return () => request.abort();
  }, [attempt, onSessionExpired, simulated, token]);

  return (
    <DirectionProvider locale="en">
      <section
        className="relay-dashboard min-w-0 rounded-xl border border-separator-border bg-background-primary-default text-text-primary"
        aria-labelledby="outcome-comparison"
      >
        <header className="grid gap-3 p-4 sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="outcome-comparison" className="text-headline-semibold">
              Outcome comparison
            </h2>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setMetrics(null);
                setError("");
                setAttempt((previous) => previous + 1);
              }}
            >
              <RiRefreshLine aria-hidden /> Refresh metrics
            </Button>
          </div>
          <SegmentedControl
            className="w-fit"
            aria-label="Outcome cohort"
            selectedKeys={[simulated ? "simulated" : "observed"]}
            onSelectionChange={(keys) => {
              const next = keys.has("simulated");
              if (next === simulated) return;
              setMetrics(null);
              setError("");
              onCohortChange(next);
            }}
          >
            <SegmentedControlItem id="simulated">
              Simulated
            </SegmentedControlItem>
            <SegmentedControlItem id="observed">Observed</SegmentedControlItem>
          </SegmentedControl>
        </header>
        {error && (
          <p
            role="alert"
            className="border-t border-separator-border p-4 text-text-error-primary"
          >
            {error}
          </p>
        )}
        {!current && !error && (
          <p
            role="status"
            className="border-t border-separator-border p-4 text-text-secondary"
          >
            Loading {simulated ? "simulated" : "observed"} outcomes…
          </p>
        )}
        {current && (
          <>
            <Table
              size="sm"
              className="table-fixed"
              aria-label={
                simulated ? "Simulated outcomes" : "Observed outcomes"
              }
            >
              <TableHeader>
                <TableColumn isRowHeader>Handling</TableColumn>
                <TableColumn>Resolved in cohort</TableColumn>
                <TableColumn>Average resolution time</TableColumn>
              </TableHeader>
              <TableBody>
                {(["manual", "assisted"] as const).map((mode) => (
                  <TableRow key={mode} id={mode}>
                    <TableCell>
                      {mode === "manual" ? "Manual" : "AI assisted"}
                    </TableCell>
                    <TableCell>
                      <span className="block text-title-3-semibold tabular-nums">
                        {current.cohorts[mode].resolved}
                      </span>
                      <span className="text-caption-1-regular text-text-secondary">
                        {current.cohorts[mode].total} session tickets
                      </span>
                    </TableCell>
                    <TableCell className="tabular-nums">
                      {duration(current.cohorts[mode].mttr_seconds)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
            <div className="grid gap-2 border-t border-separator-border p-4 sm:p-5">
              {current.improvement_percent !== null && (
                <p className="text-body-medium">
                  Average time difference{" "}
                  {current.improvement_percent === 0
                    ? "· Same average"
                    : "· Assisted was " +
                      Math.abs(current.improvement_percent).toFixed(1) +
                      "% " +
                      (current.improvement_percent > 0 ? "shorter" : "longer")}
                </p>
              )}
              <p className="text-body-2-regular text-text-secondary">
                {simulated
                  ? "These timings come from simulated outcomes. "
                  : ""}
                {current.notice}
              </p>
              <details className="text-body-2-regular text-text-secondary">
                <summary className="cursor-pointer">
                  How resolution time is counted
                </summary>
                <p className="mt-2">
                  Time runs from ticket creation to its latest verified
                  resolution. Session ticket totals include both outcome
                  cohorts.
                </p>
              </details>
            </div>
          </>
        )}
      </section>
    </DirectionProvider>
  );
}
