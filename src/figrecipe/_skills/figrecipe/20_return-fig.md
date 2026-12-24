---
description: |
  [TOPIC] Return Fig
  [DETAILS] plotting functions must return fig for composability and external save/show handling.
tags: [figrecipe-return-fig, figrecipe]
---


# Return Fig Convention

Plotting functions should `return fig` for consistency. Save and show can be handled outside of plotting functions.

```python
def plot_xxx(...):
    fig, ax = fr.subplots(axes_width_mm=85, axes_height_mm=60)
    ax.plot(x, y)
    return fig

def main(args):
    fig = plot_xxx(...)
    fr.save(fig, "output.png")
```
