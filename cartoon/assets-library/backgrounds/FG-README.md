# Foreground Plates (Phase 1.5, built 2026-12-13)

Layer order: bg-*.png → characters/props → fg-*.png (parallax: move fg slightly more).
Verify visually: `../contact-sheet-expressions-mouths-fg.jpg` (magenta, FG row).

| File | What | Method |
|---|---|---|
| fg-chadokan-bottomstrip.png (436×254) | cha-dokan counter + kettle area + stools, bottom of frame | bottom 38% of bg-chadokan, 60px alpha fade at top edge |
| fg-chadokan-stool.png (155×115) | wooden stool, transparent | rembg isnet-general-use crop of bg sheet p4 |
| fg-uthan-tree-fence.png (180×724) | mango tree trunk + bamboo fence, left edge strip | rembg isnet-anime left-strip crop of bg sheet p2, alpha hardened |
| fg-uthan-bottomstrip.png (435×260) | uthan ground, kolshi, fence, drying rack | bottom 38% of bg-uthan, alpha fade |
| fg-rasta-banana-fence.png (261×450) | banana tree + hut edge + bamboo fence, left strip | rembg isnet-anime crop of bg sheet p1, alpha hardened |
| fg-rasta-bottomstrip.png (421×246) | rasta ground + fence bottoms | bottom 38% of bg-rasta, alpha fade |

## Limits (honest)
- A clean transparent **counter+kettle** cutout could NOT be extracted: isnet-anime kept
  almost nothing, isnet-general-use kept only the stool (shipped as fg-chadokan-stool).
  The counter foreground is therefore the bottom-strip plate — it is opaque below the
  fade, so characters must stand *behind* its top edge line; feet hidden below counter
  height is actually the desired cha-dokan look, but it cannot float mid-frame.
- Bottom strips are scene crops, not separated objects: parallax shift them only a few
  px, or the duplicated ground texture vs the bg plate becomes obvious.
- Edge strips (uthan/rasta) include small house fragments — they read as frame-edge
  framing, keep them pinned to the frame edge they came from (left).
- Source resolution is the ~435px-wide bg plates; upscaling beyond ~2× softens.
