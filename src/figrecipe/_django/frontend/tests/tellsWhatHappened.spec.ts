/** The page says what happened: saved, no details, a failed read, one group. */
import { act, createElement } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { api, ApiError } from "../src/api/client";
import { useSavedMark } from "../src/components/CanvasPane/useSavedMark";
import { FigureRowItems } from "../src/components/ModelRows/FigureRowItems";
import { ElementDetails } from "../src/components/Properties/ElementDetails";
import { useEditorStore } from "../src/store/useEditorStore";
import type { PlacedFigure } from "../src/types/editor";
(globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;

const figure = (id: string, canvasKey: string) => ({ id, path: `${id}.yaml`, canvasKey, x: 0, y: 0 }) as PlacedFigure;
let mount: HTMLElement;
let root: Root;
beforeEach(() => {
  mount = document.createElement("div");
  document.body.append(mount);
  root = createRoot(mount);
  useEditorStore.setState({ placedFigures: [figure("a", "one")], selectedFigureId: "a", toast: null });
});
afterEach(() => {
  act(() => root.unmount());
  mount.remove();
  vi.useRealTimers();
  vi.restoreAllMocks();
});

function SaveButton({ save }: { save: () => Promise<void> }) {
  const [saved, run] = useSavedMark(save);
  return createElement("button", { onClick: () => void run() }, saved ? "Saved" : "Save");
}
const succeed = async () => useEditorStore.getState().showToast("Saved: a.png", "success");
const fail = async () => useEditorStore.getState().showToast("Error", "error");
const press = async (save: () => Promise<void>) => {
  act(() => root.render(createElement(SaveButton, { save })));
  await act(async () => mount.querySelector("button")!.click());
};

it("the save button stays Saved after the message is gone", async () => {
  vi.useFakeTimers();
  await press(succeed);
  act(() => vi.advanceTimersByTime(60_000));
  expect([useEditorStore.getState().toast, mount.textContent]).toEqual([null, "Saved"]);
});
it("a change of the figure takes the mark away", async () => {
  await press(succeed);
  act(() => useEditorStore.setState((s) => ({ placedFigures: s.placedFigures.map((f) => ({ ...f, x: 5 })) })));
  expect(mount.textContent).toBe("Save");
});
it("a failed save is not marked as saved", async () => {
  await press(fail);
  expect(mount.textContent).toBe("Save");
});

it("an earlier message does not take a later one away", () => {
  vi.useFakeTimers();
  const { showToast } = useEditorStore.getState();
  showToast("first", "success");
  vi.advanceTimersByTime(2900);
  showToast("second", "success");
  vi.advanceTimersByTime(200);
  expect(useEditorStore.getState().toast?.message).toBe("second");
});

const inspect = async (error: Error) => {
  vi.spyOn(api, "get").mockRejectedValue(error);
  useEditorStore.setState({ selectedElement: "ax0_title", elementDetails: null });
  await useEditorStore.getState().loadElementDetails();
  act(() => root.render(createElement(ElementDetails)));
};
it("an element without details shows no details, not a loading text", async () => {
  await inspect(new ApiError(400, "Please select a canvas element first", {}));
  expect(mount.textContent).toBe("");
});
it("details that could not be read say so", async () => {
  await inspect(new ApiError(500, "server fault", {}));
  expect(mount.textContent).toContain("server fault");
});

const rows = (keys: string[]) =>
  act(() =>
    root.render(
      createElement(FigureRowItems, {
        canvasKeys: keys, selectedFig: undefined, onShowCanvas: () => {}, hoveredGroup: null, setHoveredGroup: () => {},
      } as any),
    ),
  );
it("one figure has no coloured dot, two have one each", () => {
  rows(["one"]);
  const alone = mount.querySelectorAll(".inner-editor__tabdot").length;
  useEditorStore.setState({ placedFigures: [figure("a", "one"), figure("b", "two")] });
  rows(["one", "two"]);
  expect([alone, mount.querySelectorAll(".inner-editor__tabdot").length]).toEqual([0, 2]);
});
