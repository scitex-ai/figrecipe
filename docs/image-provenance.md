# Quickstart diagram provenance

Both gallery previews are demonstration images from the command shown in
the [examples README](../examples/README.md#diagram-layouts).

```bash
python examples/09_diagram.py
cp -f 09_diagram_out/diagram_lr.png docs/sphinx/generate_images_out/quickstart_diagram_lr.png
cp -f 09_diagram_out/diagram_tb.png docs/sphinx/generate_images_out/quickstart_diagram_tb.png
```

The Sphinx generator also runs example 09 for these two assets. The tracked
PNGs were rendered with NumPy 2.5.5 and Matplotlib 3.11.2. Regeneration with
different fonts or library versions can change individual pixels.

| Image | Dimensions | SHA256 |
| --- | --- | --- |
| `quickstart_diagram_lr.png` | 4157 × 1205 | `7cc5e475f66dfbe75a9149fc671547f55292c6664c7fba72e5fc3ee46cbdc451` |
| `quickstart_diagram_tb.png` | 1795 × 2976 | `0967963425a8f7e3498f77dbe6e1fcd8f50b410fa2d9bdc54428af5f31340d1e` |
