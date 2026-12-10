"use client";

import { useEffect, useState, type FormEvent } from "react";
import { api, type Analysis } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";

type Label = { category: string; subcategory: string; definition: string };
type Review = {
  id: string;
  decision: string;
  confirmed_classification: { category: string; subcategory: string } | null;
  comment: string;
};

export function ClassificationReview({
  analysis,
  token,
}: {
  analysis: Analysis;
  token: string;
}) {
  const [labels, setLabels] = useState<Label[]>([]);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [decision, setDecision] = useState(
    analysis.classification.category === "unknown"
      ? "needs_information"
      : "confirmed",
  );
  const [pair, setPair] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState(false);
  const url = `/api/v1/analyses/${analysis.id}/classification-reviews`;

  useEffect(() => {
    let active = true;
    Promise.all([
      api<{ labels: Label[] }>("/api/v1/taxonomy", token),
      api<{ items: Review[] }>(url, token),
    ])
      .then(([taxonomy, history]) => {
        if (active) {
          setLabels(taxonomy.labels);
          setReviews(history.items);
        }
      })
      .catch(() => {
        if (active)
          setError(
            "Could not load classification review. Reload to try again.",
          );
      });
    return () => {
      active = false;
    };
  }, [url, token]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setSaved(false);
    const label = labels.find((l) => `${l.category}/${l.subcategory}` === pair);
    try {
      const review = await api<Review>(url, token, {
        decision,
        note,
        ...(decision === "corrected" && label
          ? { category: label.category, subcategory: label.subcategory }
          : {}),
      });
      setReviews((previous) => [
        review,
        ...previous.filter((r) => r.id !== review.id),
      ]);
      setSaved(true);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save the review.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mt-5 border-t pt-4">
      <h3 className="font-semibold">Review classification</h3>
      <p className="mt-1 text-xs text-muted-foreground">
        Your decision is recorded separately from the original prediction. It
        does not resolve the ticket.
      </p>
      <form onSubmit={submit} className="mt-3 grid gap-3">
        <div>
          <label htmlFor="classification-decision">
            Classification decision
          </label>
          <select
            id="classification-decision"
            value={decision}
            onChange={(e) => setDecision(e.target.value)}
          >
            <option
              value="confirmed"
              disabled={analysis.classification.category === "unknown"}
            >
              Confirm prediction
            </option>
            <option value="corrected">Correct classification</option>
            <option value="needs_information">Need more information</option>
          </select>
        </div>
        {decision === "corrected" && (
          <div>
            <label htmlFor="classification-correction">
              Correct category and subcategory
            </label>
            <select
              id="classification-correction"
              required
              value={pair}
              onChange={(e) => setPair(e.target.value)}
            >
              <option value="">Select a classification</option>
              {labels.map((l) => (
                <option
                  key={`${l.category}/${l.subcategory}`}
                  value={`${l.category}/${l.subcategory}`}
                >
                  {l.category} / {l.subcategory}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs text-muted-foreground">
              {
                labels.find((l) => `${l.category}/${l.subcategory}` === pair)
                  ?.definition
              }
            </p>
          </div>
        )}
        <div>
          <label htmlFor="classification-note">
            Classification review note
          </label>
          <Textarea
            id="classification-note"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            required
            minLength={5}
            maxLength={2000}
          />
        </div>
        <Button
          type="submit"
          disabled={
            busy ||
            !labels.length ||
            (decision === "confirmed" &&
              analysis.classification.category === "unknown")
          }
        >
          {busy ? "Saving review…" : "Save classification review"}
        </Button>
        {error && (
          <p role="alert" className="text-sm text-red-700">
            {error}
          </p>
        )}
        {saved && (
          <p role="status" className="text-sm text-emerald-800">
            Classification review saved.
          </p>
        )}
      </form>
      {reviews.length > 0 && (
        <div className="mt-3 rounded-md bg-muted p-3 text-sm">
          <p className="font-medium">
            Latest analyst decision: {reviews[0].decision.replaceAll("_", " ")}
          </p>
          {reviews[0].confirmed_classification && (
            <p>
              {reviews[0].confirmed_classification.category} /{" "}
              {reviews[0].confirmed_classification.subcategory}
            </p>
          )}
          <p className="mt-1 text-xs text-muted-foreground">
            {reviews[0].comment}
          </p>
        </div>
      )}
    </div>
  );
}
