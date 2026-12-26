"""Agency-grade printable / PDF-ready PPM Storyboard Sheet HTML renderer."""

from __future__ import annotations

import html

from viral_pakuri.models import PakuriBlueprint


def render_ppm_sheet(bp: PakuriBlueprint, project_id: str) -> str:
    e = html.escape
    pal_parts = []
    for c in (bp.recommended_visual_system.get("palette") or [])[:6]:
        pal_parts.append(
            f'<span class="sw"><i style="background:{e(str(c))}"></i>{e(str(c))}</span>'
        )
    pal_html = "".join(pal_parts) or "<span>—</span>"

    hook_rows = []
    for i, h in enumerate(bp.hook_variants[:3]):
        code = chr(65 + i)
        src_ref = f"← {e(h.source_slug)} #{h.source_shot:02d}" if h.source_slug else ""
        hook_rows.append(
            f"<tr>"
            f'<td class="hcode">HOOK {code}</td>'
            f'<td><b>“{e(h.spoken_line)}”</b><div class="osd">{e(h.on_screen_text)}</div></td>'
            f'<td class="hdir">{e(h.visual_direction)}<div class="hsrc">{src_ref}</div></td>'
            f"</tr>"
        )

    cards_html = []
    for b in bp.storyboard:
        if b.generated_image_path:
            img_url = f"/api/blueprints/{e(bp.blueprint_id)}/artifact/{e(b.generated_image_path)}?project_id={e(project_id)}"
            tag = "CONCEPT FRAME"
        elif b.source_slug:
            img_url = f"/api/dissections/{e(b.source_slug)}/artifact/frames/shot_{b.source_shot:02d}.jpg?project_id={e(project_id)}"
            tag = f"REF {e(b.source_slug[:14])} #{b.source_shot:02d}"
        else:
            img_url = ""
            tag = "SHOT"

        img_tag = f'<img decoding="sync" loading="eager" src="{img_url}" alt="Scene {b.beat_number}">' if img_url else ""
        prov_tag = f'<div class="prov">← {e(b.borrowed_element)}</div>' if b.borrowed_element else ""
        cards_html.append(
            f'<div class="card">'
            f'<div class="frame">{img_tag}'
            f'<span class="num">#{b.beat_number:02d} · {e(b.time_range)} · {e(b.narrative_role.upper())}</span>'
            f'<span class="tag">{tag}</span></div>'
            f'<div class="body">'
            f'<div class="say">“{e(b.spoken_script)}”</div>'
            f'<div class="osd">{e(b.on_screen_text)}</div>'
            f'<div class="vis">{e(b.visual_action)}</div>'
            f'<div class="meta">{e(b.shot_scale)} · {e(b.camera_move)} · {e(b.person_placement)}</div>'
            f"{prov_tag}"
            f'<div class="chk">☐ Filmed &nbsp;&nbsp; ☐ Audio clean &nbsp;&nbsp; ☐ Captions</div>'
            f"</div></div>"
        )

    target_cpm = bp.recommended_pacing.get("target_cpm", "—")
    first_cut = bp.recommended_pacing.get("first_cut_s", "—")
    lighting = str(bp.recommended_visual_system.get("lighting_style", "—"))
    ctemp = str(bp.recommended_visual_system.get("color_temp", "—"))


    ls = bp.launch_strategy
    strat_rows = []
    if ls and ls.channel_plays:
        for cp in ls.channel_plays:
            strat_rows.append(
                f"<tr><td class='hcode'>{e(cp.channel)}</td>"
                f"<td><b>{e(cp.format_spec)}</b><div class='vis'>{e(cp.post_copy)}</div></td>"
                f"<td class='hdir'>{e(cp.distribution_tactic)}<div class='hsrc'>KPI: {e(cp.kpi_target)}</div></td></tr>"
            )
    strat_html = (
        f"<h2>Launch &amp; Distribution Playbook</h2>"
        f"<div class='strip'><span><b>Positioning:</b> {e(ls.positioning_angle)}</span>"
        f"<span><b>Test Protocol:</b> {e(ls.hook_test_protocol)}</span></div>"
        f"<table><tbody>{''.join(strat_rows)}</tbody></table>"
        if strat_rows
        else ""
    )

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>PPM Storyboard — {e(bp.product_name)}</title>
<style>
  @page {{ size: landscape; margin: 12mm; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font: 13px/1.5 -apple-system, BlinkMacSystemFont, "Pretendard", "Inter", sans-serif; color: #111318; background: #fff; padding: 28px 34px; max-width: 1240px; margin: 0 auto; }}
  .head {{ display: flex; justify-content: space-between; align-items: flex-end; border-bottom: 2px solid #111318; padding-bottom: 14px; margin-bottom: 16px; gap: 16px; }}
  .head h1 {{ font-size: 24px; letter-spacing: -0.025em; }}
  .head p {{ color: #525866; margin-top: 3px; max-width: 740px; }}
  .print-btn {{ padding: 8px 16px; border-radius: 8px; background: #111318; color: #fff; border: 0; font-weight: 600; cursor: pointer; }}
  .strip {{ display: flex; flex-wrap: wrap; gap: 18px; align-items: center; padding: 10px 14px; background: #f8f9fb; border: 1px solid #e5e7eb; border-radius: 8px; margin-bottom: 16px; font-size: 12px; }}
  .sw {{ display: inline-flex; align-items: center; gap: 5px; margin-right: 10px; font: 600 11px monospace; }}
  .sw i {{ display: inline-block; width: 13px; height: 13px; border-radius: 4px; border: 1px solid rgba(0,0,0,.15); }}
  h2 {{ font-size: 12.5px; text-transform: uppercase; letter-spacing: 0.05em; color: #525866; margin: 18px 0 8px; }}
  table {{ width: 100%; border-collapse: collapse; margin-bottom: 16px; border: 1px solid #e5e7eb; }}
  td {{ padding: 9px 12px; border-bottom: 1px solid #e5e7eb; vertical-align: top; }}
  .hcode {{ font: 700 12px monospace; white-space: nowrap; color: #e11d48; width: 88px; }}
  .hdir {{ font-size: 12px; color: #525866; width: 42%; }}
  .hsrc {{ font: 11px monospace; color: #8a909e; margin-top: 2px; }}
  .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }}
  .card {{ border: 1px solid #d8dce3; border-radius: 10px; overflow: hidden; break-inside: avoid; display: flex; flex-direction: column; }}
  .frame {{ position: relative; aspect-ratio: 16/9; background: #101218; }}
  .frame {{ overflow: hidden; }}
  .frame img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; }}
  .num {{ position: absolute; top: 7px; left: 7px; background: rgba(17,19,24,.86); color: #fff; font: 700 10.5px monospace; padding: 2px 7px; border-radius: 4px; }}
  .tag {{ position: absolute; bottom: 7px; right: 7px; background: rgba(255,255,255,.92); color: #111318; font: 600 9.5px monospace; padding: 2px 6px; border-radius: 4px; }}
  .body {{ padding: 10px 12px; display: flex; flex-direction: column; gap: 5px; flex: 1; }}
  .say {{ font-weight: 700; font-size: 13px; }}
  .osd {{ font: 600 11px monospace; background: #f3f4f6; padding: 2px 6px; border-radius: 4px; display: inline-block; margin-top: 2px; }}
  .vis {{ font-size: 12px; color: #374151; }}
  .meta {{ font: 11px monospace; color: #6b7280; }}
  .prov {{ font-size: 11px; color: #e11d48; }}
  .chk {{ margin-top: auto; padding-top: 6px; border-top: 1px dashed #e5e7eb; font: 10.5px monospace; color: #6b7280; }}
  @media print {{ .print-btn {{ display: none; }} body {{ padding: 0; }} }}
</style></head>
<body>
  <div class="head">
    <div>
      <h1>PPM Storyboard · {e(bp.product_name)}</h1>
      <p>{e(bp.product_summary)}</p>
    </div>
    <button class="print-btn" onclick="window.print()">Print / Save PDF</button>
  </div>
  <div class="strip">
    <span><b>Pacing:</b> {target_cpm} CPM · first cut {first_cut}s</span>
    <span><b>Look:</b> {e(lighting)} · {e(ctemp)}</span>
    <span><b>Palette:</b> {pal_html}</span>
  </div>
  <h2>Modular Hook Test Matrix (Film 3 Openers × 1 Shared Body)</h2>
  <table><tbody>{"".join(hook_rows)}</tbody></table>
  <h2>Shot-by-Shot Production Storyboard ({len(bp.storyboard)} Scenes)</h2>
  <div class="grid">{"".join(cards_html)}</div>
  {strat_html}
</body></html>"""
