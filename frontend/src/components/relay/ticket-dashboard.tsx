"use client";

import type { ReactNode } from "react";
import { RiRefreshLine } from "@remixicon/react";
import { Chip } from "@/components/base/badges/chip";
import { SearchField } from "@/components/base/search-field/search-field";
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
import type { Ticket } from "@/lib/api";
import { cx } from "@/utils/cx";

export type QueueFilters = {
  query: string;
  status: "all" | "open" | "resolved";
};

const ticketDate = new Intl.DateTimeFormat(undefined, {
  month: "short",
  day: "numeric",
  hour: "numeric",
  minute: "2-digit",
});

export function TicketDashboard({
  tickets,
  selectedId,
  filters,
  onFiltersChange,
  busy,
  onOpen,
  onRefresh,
  onClose,
  onCreate,
  children,
}: {
  tickets: Ticket[];
  selectedId?: string;
  filters: QueueFilters;
  onFiltersChange: (filters: QueueFilters) => void;
  busy: boolean;
  onOpen: (ticket: Ticket) => void;
  onRefresh: () => void;
  onClose: () => void;
  onCreate: () => void;
  children: ReactNode;
}) {
  const resolved = tickets.filter(
    (ticket) => ticket.status === "resolved",
  ).length;
  const query = filters.query.trim().toLowerCase().replace(/^#/, "");
  const results = tickets.filter(
    (ticket) =>
      (filters.status === "all" || ticket.status === filters.status) &&
      [ticket.id, ticket.title, ticket.description, ticket.application].some(
        (value) => value.toLowerCase().includes(query),
      ),
  );

  return (
    <DirectionProvider locale="en">
      <div className="relay-dashboard min-w-0 space-y-4 text-text-primary">
        <dl
          aria-label="Session ticket counts"
          className="grid grid-cols-3 divide-x divide-separator-border rounded-xl border border-separator-border bg-background-primary-default"
        >
          {[
            ["All tickets", tickets.length],
            ["Open", tickets.length - resolved],
            ["Resolved", resolved],
          ].map(([label, count]) => (
            <div key={label} className="min-w-0 px-3 py-3 sm:px-5">
              <dt className="text-caption-1-medium text-text-secondary">
                {label}
              </dt>
              <dd className="text-title-2-semibold tabular-nums">{count}</dd>
            </div>
          ))}
        </dl>

        <div
          className={cx(
            "grid items-start gap-4",
            selectedId && "xl:grid-cols-[minmax(20rem,1fr)_minmax(0,2fr)]",
          )}
        >
          <section
            aria-labelledby="ticket-queue"
            className="min-w-0 rounded-xl border border-separator-border bg-background-primary-default"
          >
            <div className="grid gap-3 p-3 sm:p-4">
              <header className="flex flex-wrap items-center justify-between gap-2">
                <h2
                  id="ticket-queue"
                  tabIndex={-1}
                  className="text-headline-semibold"
                >
                  Ticket queue
                </h2>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={onRefresh}
                  disabled={busy}
                >
                  <RiRefreshLine aria-hidden /> Refresh
                </Button>
              </header>

              {tickets.length > 0 && (
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <SearchField
                    aria-label="Search tickets"
                    className="max-w-xs"
                    shape="rounded"
                    placeholder="Ticket ID, application, or symptom"
                    value={filters.query}
                    onChange={(value) =>
                      onFiltersChange({ ...filters, query: value })
                    }
                  />
                  <SegmentedControl
                    aria-label="Ticket status"
                    selectedKeys={[filters.status]}
                    onSelectionChange={(keys) => {
                      const status = keys.has("open")
                        ? "open"
                        : keys.has("resolved")
                          ? "resolved"
                          : "all";
                      onFiltersChange({ ...filters, status });
                    }}
                  >
                    <SegmentedControlItem id="all">All</SegmentedControlItem>
                    <SegmentedControlItem id="open">Open</SegmentedControlItem>
                    <SegmentedControlItem id="resolved">
                      Resolved
                    </SegmentedControlItem>
                  </SegmentedControl>
                </div>
              )}
            </div>
            {tickets.length === 0 ? (
              <div className="grid justify-items-start gap-3 border-t border-separator-border p-4">
                <p className="text-text-secondary">
                  {busy ? "Loading tickets…" : "No tickets in this session."}
                </p>
                <Button variant="outline" onClick={onCreate} disabled={busy}>
                  Create first ticket
                </Button>
              </div>
            ) : (
              <Table
                key={selectedId ? "compact" : "full"}
                aria-label="Session tickets"
                size="sm"
                className="table-fixed"
                aria-busy={busy}
              >
                <TableHeader>
                  <TableColumn isRowHeader>Ticket</TableColumn>
                  <TableColumn className="w-24">Status</TableColumn>
                  {!selectedId && (
                    <TableColumn className="hidden w-28 sm:table-cell">
                      Handling
                    </TableColumn>
                  )}
                  {!selectedId && (
                    <TableColumn className="hidden w-44 md:table-cell">
                      Created
                    </TableColumn>
                  )}
                </TableHeader>
                <TableBody
                  items={results}
                  renderEmptyState={() => (
                    <p className="p-2 text-text-secondary">
                      No tickets match your filters.
                    </p>
                  )}
                >
                  {(ticket) => (
                    <TableRow
                      id={ticket.id}
                      className={cx(ticket.id === selectedId && "bg-accent-50")}
                    >
                      <TableCell>
                        <button
                          type="button"
                          disabled={busy}
                          aria-pressed={ticket.id === selectedId}
                          onClick={() => onOpen(ticket)}
                          className="block w-full rounded-md py-1.5 text-start outline-none focus-visible:ring-2 focus-visible:ring-border-focus-ring"
                        >
                          <span className="block text-body-medium hover:underline">
                            {ticket.title}
                          </span>
                          <span className="block text-caption-1-regular text-text-secondary">
                            #{ticket.id.slice(0, 8).toUpperCase()} ·{" "}
                            {ticket.application || "Application unknown"}
                            <span className={cx(!selectedId && "sm:hidden")}>
                              {" · "}
                              {ticket.handling_mode === "manual"
                                ? "Manual"
                                : "Assisted"}
                            </span>
                          </span>
                        </button>
                      </TableCell>
                      <TableCell>
                        <Chip
                          variant="caption"
                          color={ticket.status === "resolved" ? "lime" : "gray"}
                        >
                          {ticket.status === "resolved" ? "Resolved" : "Open"}
                        </Chip>
                      </TableCell>
                      {!selectedId && (
                        <TableCell className="hidden sm:table-cell">
                          {ticket.handling_mode === "manual"
                            ? "Manual"
                            : "Assisted"}
                        </TableCell>
                      )}
                      {!selectedId && (
                        <TableCell className="hidden md:table-cell">
                          <time dateTime={ticket.created_at}>
                            {ticketDate.format(new Date(ticket.created_at))}
                          </time>
                        </TableCell>
                      )}
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            )}
            <div role="status" aria-live="polite" className="sr-only">
              {results.length} of {tickets.length} tickets shown
            </div>
          </section>
          {selectedId && (
            <div className="min-w-0">
              <Button
                variant="ghost"
                size="sm"
                onClick={onClose}
                disabled={busy}
                className="mb-2"
              >
                Show full queue
              </Button>
              {children}
            </div>
          )}
        </div>
      </div>
    </DirectionProvider>
  );
}
