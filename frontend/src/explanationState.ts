import type { ExplanationResult } from "./types";

export interface ExplanationState {
  /** snapshot id currently displayed; guards stale responses after a switch */
  selectedId: string;
  /** monotonically increasing id of the active explanation request */
  generation: number;
  running: boolean;
  explanation: ExplanationResult | null;
  error: string | null;
}

export type ExplanationAction =
  | { type: "select"; id: string }
  | { type: "start"; generation: number }
  | { type: "result"; generation: number; result: ExplanationResult }
  | { type: "failure"; generation: number; error: string };

export function initialExplanationState(): ExplanationState {
  return {
    selectedId: "",
    generation: 0,
    running: false,
    explanation: null,
    error: null,
  };
}

/**
 * State transitions for explanation requests.
 *
 * A snapshot switch bumps the generation and clears loading/error/explanation
 * state immediately. A response from an older generation is ignored, so it
 * cannot overwrite the newly selected snapshot or leave the button stuck in
 * "Explaining…".
 */
export function explanationReducer(
  state: ExplanationState,
  action: ExplanationAction,
): ExplanationState {
  switch (action.type) {
    case "select":
      if (state.selectedId === action.id) return state;
      return {
        ...state,
        selectedId: action.id,
        generation: state.generation + 1,
        running: false,
        explanation: null,
        error: null,
      };
    case "start":
      return { ...state, generation: action.generation, running: true, error: null };
    case "result":
      if (action.generation !== state.generation) return state;
      return {
        ...state,
        running: false,
        explanation: action.result,
        error: null,
      };
    case "failure":
      if (action.generation !== state.generation) return state;
      return {
        ...state,
        running: false,
        explanation: null,
        error: action.error,
      };
  }
}
