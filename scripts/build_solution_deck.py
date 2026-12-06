"""Build the executive 11-slide Innodata Solution Deck PDF for Team Striders."""
from __future__ import annotations

import base64
import io
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "STRIDERS_SUBMIT_NOW"
SHOT_DIR = ROOT / "FINAL_SUBMISSION" / "screenshots"
TMPL_DIR = ROOT / "FINAL_SUBMISSION" / "template_media"
EDGE_PATH = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def encode_image(path: Path, max_width: int = 1280, quality: int = 86, as_png: bool = False) -> str:
    """Encode local template or screenshot image as data URI while keeping PDF < 5 MB."""
    if not path.exists():
        raise FileNotFoundError(f"Missing image asset: {path}")
    if as_png and path.stat().st_size < 120_000:
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    with Image.open(path) as im:
        rgb = im.convert("RGB")
        if rgb.width > max_width:
            ratio = max_width / float(rgb.width)
            rgb = rgb.resize((max_width, int(rgb.height * ratio)), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=quality, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"


def content_slide(bg_header_uri: str, slide_num: int, title: str, subtitle: str, body_html: str) -> str:
    """Wrap Slides 2-10 inside the official Innodata black header and gradient bottom strip."""
    return f"""
    <section class="slide tmpl-content" style="background-image: url('{bg_header_uri}');">
      <div class="content-frame">
        <div class="section-header">
          <h2>{title}</h2>
          <p class="section-sub">{subtitle}</p>
        </div>
        <div class="section-body">
          {body_html}
        </div>
      </div>
      <div class="bottom-strip">
        <span>BoundaryForge · Team Striders</span>
        <span>{slide_num} / 11</span>
      </div>
    </section>
    """


def build_html() -> str:
    bg_slide1 = encode_image(TMPL_DIR / "image2.png", max_width=1600, quality=88)
    bg_inner = encode_image(TMPL_DIR / "image1.png", as_png=True)
    bg_slide11 = encode_image(TMPL_DIR / "image3.png", max_width=1600, quality=88)

    img_overview = encode_image(SHOT_DIR / "overview.png", max_width=1100, quality=88)
    img_validation = encode_image(SHOT_DIR / "validation_lab.png", max_width=1050, quality=86)
    img_analytics = encode_image(SHOT_DIR / "research_analytics.png", max_width=1050, quality=86)

    slides: list[str] = []

    # ------------------------------------------------------------------ SLIDE 1
    slides.append(
        f"""
    <section class="slide tmpl-cover" style="background-image: url('{bg_slide1}');">
      <div class="cover-lower">
        <div class="cover-table">
          <div class="cover-row">
            <div class="c-lbl">Team Name :</div>
            <div class="c-val"><strong>Striders</strong><span class="tag-track">Coding Task Factory</span></div>
          </div>
          <div class="cover-row">
            <div class="c-lbl">Team Leader Name :</div>
            <div class="c-val"><strong>Madugula Vasudha</strong> &nbsp;&nbsp;|&nbsp;&nbsp; Team Member : <strong>Phanisri Yemineni</strong></div>
          </div>
          <div class="cover-row">
            <div class="c-lbl">Problem Statement :</div>
            <div class="c-val">
              <strong>BoundaryForge</strong> — Repository-Grounded Feature Task Synthesis through Compositional Executable Oracles
              <div class="cover-subline">Grounded in Pallets Click 8.5.1 · Evaluated with Harbor v0.25.0 Linux Containers</div>
            </div>
          </div>
        </div>
      </div>
      <div class="bottom-strip">
        <span>Generate with Precision. Evaluate with Evidence.</span>
        <span>1 / 11</span>
      </div>
    </section>
    """
    )

    # ------------------------------------------------------------------ SLIDE 2
    slides.append(
        content_slide(
            bg_inner,
            2,
            "Brief About the Idea",
            "An automated Oracle-First benchmark factory that turns real repositories into verifiable AI coding challenges.",
            """
            <div class="statement-banner">
              BoundaryForge analyzes a live open-source repository (<strong>Pallets Click 8.5.1</strong>), derives unambiguous feature specifications and independent behavioral tests <strong>before any solution patch is written</strong>, and packages each challenge into an isolated <strong>Harbor v0.25.0</strong> container.
            </div>
            <div class="grid-3">
              <div class="pillar-card accent-red">
                <div class="pillar-num">01 · THE CHALLENGE</div>
                <h3>Patch-First Benchmarks Leak Bias</h3>
                <p>Conventional task pipelines draft a patch first and extract tests from that code. Assertions end up memorizing one author's style while overlooking subtle edge-case failures.</p>
                <div class="pillar-stat">Native regression alone caught <strong>0 of 24</strong> defects</div>
              </div>
              <div class="pillar-card accent-navy">
                <div class="pillar-num">02 · OUR INNOVATION</div>
                <h3>Oracle-First Behavioral Synthesis</h3>
                <p>BoundaryForge anchors expected behavior to the unmodified baseline repository across three dimensions: core feature logic, backward preservation, and cross-option interactions.</p>
                <div class="pillar-stat">Accepted <strong>10 of 10</strong> valid solutions · Rejected <strong>20 of 20</strong> faults</div>
              </div>
              <div class="pillar-card accent-teal">
                <div class="pillar-num">03 · EVALUATION READY</div>
                <h3>Reproducible Container Verification</h3>
                <p>Each generated task runs unmodified upstream regression tests alongside new feature witnesses inside Docker Linux containers with deterministic scoring.</p>
                <div class="pillar-stat">Harbor matrix verified <strong>10 of 10</strong> grading trials</div>
              </div>
            </div>
            """,
        )
    )

    # ------------------------------------------------------------------ SLIDE 3
    slides.append(
        content_slide(
            bg_inner,
            3,
            "Opportunity & Key Differentiation",
            "How BoundaryForge eliminates specification leakage compared to existing benchmark pipelines.",
            """
            <div class="split-2">
              <div class="stack-2">
                <div class="contrast-card bad">
                  <div class="tag-pill red">CONVENTIONAL CODE-FIRST PIPELINES</div>
                  <h3>Write Patch First, Extract Tests Afterward</h3>
                  <div class="step-pills bad">
                    <span>Draft Solution</span>
                    <span>&rsaquo;</span>
                    <span>Copy Behaviour</span>
                    <span>&rsaquo;</span>
                    <span>Brittle Assertions</span>
                  </div>
                  <p>Tests mirror implementation details rather than user requirements, causing false failures on valid alternative agents and letting edge-case bugs slip through.</p>
                </div>

                <div class="contrast-card good">
                  <div class="tag-pill navy">BOUNDARYFORGE UNIQUE VALUE PROPOSITION</div>
                  <h3>Compositional Oracles Built Before Candidate Code</h3>
                  <div class="step-pills good">
                    <span>Probe Structure</span>
                    <span>&rsaquo;</span>
                    <span>Compile Spec + Oracle</span>
                    <span>&rsaquo;</span>
                    <span>Admit via Fault Gate</span>
                  </div>
                  <ul class="clean-bullets">
                    <li><strong>Implementation Independence:</strong> Both reference and alternative solutions pass equally.</li>
                    <li><strong>Automated Fault Gate:</strong> Rejects tasks unless all 4 semantic defect classes fail.</li>
                    <li><strong>Untouched Native Baseline:</strong> Preserves all 2,357 upstream Click pytest checks.</li>
                  </ul>
                </div>
              </div>

              <div class="chart-card">
                <div class="tag-pill slate">PRELIMINARY EMPIRICAL SENSITIVITY · 24 SEMANTIC MUTANTS</div>
                <h3>Fault Detection Rate vs. Alternative Test Strategies</h3>
                <p class="chart-desc">Ablation conducted on our preliminary Python benchmark (Toolz &amp; NetworkX) prior to official Pallets Click deployment:</p>
                <div class="bar-group">
                  <div class="b-item"><span><strong>BoundaryForge Oracle</strong></span><div class="b-bg"><div class="b-fg navy" style="width:100%"></div></div><strong>24 / 24</strong></div>
                  <div class="b-item"><span>Feature-Focused Suite</span><div class="b-bg"><div class="b-fg blue" style="width:91.6%"></div></div><strong>22 / 24</strong></div>
                  <div class="b-item"><span>Unstructured Prompt</span><div class="b-bg"><div class="b-fg muted" style="width:83.3%"></div></div><strong>20 / 24</strong></div>
                  <div class="b-item"><span>Mixed Assertions</span><div class="b-bg"><div class="b-fg muted" style="width:66.6%"></div></div><strong>16 / 24</strong></div>
                  <div class="b-item"><span>Native Regression Only</span><div class="b-bg"><div class="b-fg red" style="width:3%"></div></div><strong>0 / 24</strong></div>
                </div>
                <div class="chart-foot">Consistent discrimination carried forward to Click 8.5.1, where all 20 injected semantic faults were rejected.</div>
              </div>
            </div>
            """,
        )
    )

    # ------------------------------------------------------------------ SLIDE 4
    slides.append(
        content_slide(
            bg_inner,
            4,
            "Features & Synthesized Benchmark Tasks",
            "Five substantively distinct feature tasks generated on Pallets Click 8.5.1 with zero external runtime dependencies.",
            """
            <table class="exec-table">
              <thead>
                <tr>
                  <th>Task Package</th>
                  <th>Subsystem</th>
                  <th>New Capability Added</th>
                  <th>Preservation &amp; Edge-Case Guarantees</th>
                  <th>Verification</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td><strong>Mutually Exclusive Option Groups</strong></td>
                  <td>Core Parameter Parsing</td>
                  <td>Declarative <code>exclusive_group</code> conflict enforcement on CLI options</td>
                  <td>Flags CLI and environment variable conflicts while keeping defaults and multi-value options intact</td>
                  <td><span class="pass-badge">4/4 Checks · 4/4 Faults</span></td>
                </tr>
                <tr>
                  <td><strong>Command Group Aliases</strong></td>
                  <td>Command Routing</td>
                  <td>Canonical subcommand routing with optional deprecation warnings</td>
                  <td>Prioritizes canonical names, normalizes tokens, chains groups cleanly, and keeps help concise</td>
                  <td><span class="pass-badge">4/4 Checks · 4/4 Faults</span></td>
                </tr>
                <tr>
                  <td><strong>Context-Aware Option Visibility</strong></td>
                  <td>Dynamic Help &amp; Completion</td>
                  <td>Callable context predicate hiding options conditionally in help output</td>
                  <td>Updates both rendered help and shell completion while accepting the flag when invoked</td>
                  <td><span class="pass-badge">4/4 Checks · 4/4 Faults</span></td>
                </tr>
                <tr>
                  <td><strong>Bounded Prompt Retries</strong></td>
                  <td>Terminal UI Prompts</td>
                  <td>Finite retry budget for interactive validation and confirmation prompts</td>
                  <td>Enforces attempt ceiling cleanly across mismatches while masking hidden password inputs</td>
                  <td><span class="pass-badge">4/4 Checks · 4/4 Faults</span></td>
                </tr>
                <tr>
                  <td><strong>Canonical Choice Aliases</strong></td>
                  <td>Typed Input Validation</td>
                  <td>Alias-to-canonical normalization for choice parameters and enums</td>
                  <td>Honors case-insensitive matching and custom normalizers without cluttering help metavars</td>
                  <td><span class="pass-badge">4/4 Checks · 4/4 Faults</span></td>
                </tr>
              </tbody>
            </table>
            <div class="two-notes">
              <div class="note-box"><strong>Baseline Integrity:</strong> All 2,357 existing Click regression tests pass unmodified across every task.</div>
              <div class="note-box"><strong>Harbor Standard Packaging:</strong> Each task ships with complete instructions, environment container, reference patch, and grading verifier.</div>
            </div>
            """,
        )
    )

    # ------------------------------------------------------------------ SLIDE 5
    slides.append(
        content_slide(
            bg_inner,
            5,
            "Process Flow & Automated Admission Gate",
            "An eight-stage synthesis pipeline that blocks weak or ambiguous benchmarks before container packaging.",
            """
            <div class="diagram-card">
              <svg viewBox="0 0 1160 250" width="100%" height="236" xmlns="http://www.w3.org/2000/svg" font-family="Calibri, Segoe UI, Arial, sans-serif">
                <defs>
                  <marker id="arrN" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#1D4ED8"/></marker>
                  <marker id="arrT" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#0F766E"/></marker>
                  <marker id="arrD" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#DC2626"/></marker>
                </defs>

                <rect x="16" y="16" width="236" height="72" rx="10" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.5"/>
                <text x="32" y="38" font-size="11.5" font-weight="800" fill="#1D4ED8">STAGE 1 · BASELINE</text>
                <text x="32" y="58" font-size="14.5" font-weight="700" fill="#0F172A">Pin Target Repository</text>
                <text x="32" y="75" font-size="12" fill="#475569">Clean Pallets Click 8.5.1 checkout</text>
                <line x1="252" y1="52" x2="290" y2="52" stroke="#1D4ED8" stroke-width="2" marker-end="url(#arrN)"/>

                <rect x="298" y="16" width="236" height="72" rx="10" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.5"/>
                <text x="314" y="38" font-size="11.5" font-weight="800" fill="#1D4ED8">STAGE 2 · DISCOVERY</text>
                <text x="314" y="58" font-size="14.5" font-weight="700" fill="#0F172A">Probe Structural Hooks</text>
                <text x="314" y="75" font-size="12" fill="#475569">Locate safe public API extensions</text>
                <line x1="534" y1="52" x2="572" y2="52" stroke="#1D4ED8" stroke-width="2" marker-end="url(#arrN)"/>

                <rect x="580" y="16" width="252" height="72" rx="10" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.8"/>
                <text x="596" y="38" font-size="11.5" font-weight="800" fill="#1E40AF">STAGE 3 · SPECIFICATION</text>
                <text x="596" y="58" font-size="14.5" font-weight="700" fill="#0F172A">Compile Feature Contract</text>
                <text x="596" y="75" font-size="12" fill="#334155">Core, Preservation &amp; Interaction rules</text>
                <line x1="832" y1="52" x2="870" y2="52" stroke="#1D4ED8" stroke-width="2" marker-end="url(#arrN)"/>

                <rect x="878" y="16" width="264" height="72" rx="10" fill="#EFF6FF" stroke="#2563EB" stroke-width="1.8"/>
                <text x="894" y="38" font-size="11.5" font-weight="800" fill="#1E40AF">STAGE 4 · ORACLE</text>
                <text x="894" y="58" font-size="14.5" font-weight="700" fill="#0F172A">Build Independent Witnesses</text>
                <text x="894" y="75" font-size="12" fill="#334155">Anchored to unmodified baseline behavior</text>

                <path d="M1010,88 L1010,114 L134,114 L134,138" fill="none" stroke="#1D4ED8" stroke-width="2" marker-end="url(#arrN)"/>

                <rect x="16" y="144" width="236" height="76" rx="10" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.5"/>
                <text x="32" y="167" font-size="11.5" font-weight="800" fill="#1D4ED8">STAGE 5 · PROBES</text>
                <text x="32" y="187" font-size="14.5" font-weight="700" fill="#0F172A">Generate Valid &amp; Faulty Sets</text>
                <text x="32" y="205" font-size="12" fill="#475569">2 valid designs + 4 defect mutants</text>
                <line x1="252" y1="182" x2="290" y2="182" stroke="#1D4ED8" stroke-width="2" marker-end="url(#arrN)"/>

                <rect x="298" y="144" width="230" height="76" rx="10" fill="#F8FAFC" stroke="#CBD5E1" stroke-width="1.5"/>
                <text x="314" y="167" font-size="11.5" font-weight="800" fill="#1D4ED8">STAGE 6 · VERIFICATION</text>
                <text x="314" y="187" font-size="14.5" font-weight="700" fill="#0F172A">Execute Full Suite Replay</text>
                <text x="314" y="205" font-size="12" fill="#475569">2,357 regression + feature checks</text>
                <line x1="528" y1="182" x2="558" y2="182" stroke="#1D4ED8" stroke-width="2" marker-end="url(#arrN)"/>

                <polygon points="658,134 756,182 658,230 560,182" fill="#FFFFFF" stroke="#1E40AF" stroke-width="2.2"/>
                <text x="658" y="176" text-anchor="middle" font-size="11.5" font-weight="800" fill="#0F172A">QUALITY GATE</text>
                <text x="658" y="193" text-anchor="middle" font-size="11" font-weight="700" fill="#1D4ED8">Valid Pass &amp; All Caught?</text>

                <path d="M726,158 L774,152" fill="none" stroke="#DC2626" stroke-width="1.8" marker-end="url(#arrD)"/>
                <text x="739" y="146" font-size="10.5" font-weight="800" fill="#DC2626">NO</text>
                <rect x="780" y="135" width="180" height="34" rx="8" fill="#FEF2F2" stroke="#DC2626" stroke-width="1.4"/>
                <text x="794" y="156" font-size="12" font-weight="700" fill="#991B1B">Reject &amp; Log Diagnostic</text>

                <path d="M756,182 L780,196" fill="none" stroke="#0F766E" stroke-width="2" marker-end="url(#arrT)"/>
                <text x="752" y="176" font-size="11" font-weight="800" fill="#0F766E">YES</text>
                <rect x="784" y="180" width="358" height="58" rx="10" fill="#ECFDF5" stroke="#0F766E" stroke-width="1.8"/>
                <text x="800" y="202" font-size="11.5" font-weight="800" fill="#065F46">STAGES 7 &amp; 8 · CONTAINER PACKAGING</text>
                <text x="800" y="222" font-size="13" font-weight="700" fill="#0F172A">Export Harbor Package &amp; Grade Docker Trials</text>
              </svg>
            </div>

            <div class="case-strip">
              <div class="case-head">Illustrative Walkthrough — Mutually Exclusive Option Groups</div>
              <div class="case-grid">
                <div><span>Target Hook</span>Click Option parsing logic</div>
                <div><span>Oracle Contract</span>Detects CLI + environment conflicts while preserving defaults</div>
                <div><span>Defect Filtering</span>4 / 4 injected semantic defects rejected</div>
                <div><span>Container Score</span>Baseline 0.0 (23.6s) vs. Oracle 1.0 (24.1s)</div>
              </div>
            </div>
            """,
        )
    )

    # ------------------------------------------------------------------ SLIDE 6
    slides.append(
        content_slide(
            bg_inner,
            6,
            "Solution Wireframes & Live Studio Interface",
            "Interactive BoundaryForge web workspace built for inspecting requirements, running mutant checks, and auditing Harbor trials.",
            f"""
            <div class="gallery-grid">
              <div class="frame-main">
                <div class="frame-bar"><strong>Overview Command Center</strong><span>Click 8.5.1 · 10/10 Harbor Ready</span></div>
                <img src="{img_overview}" alt="BoundaryForge Overview" class="shot-lg"/>
                <p>Summarizes active repository context, task acceptance metrics, and container status at a glance.</p>
              </div>
              <div class="frame-side">
                <div class="frame-sm">
                  <div class="frame-bar"><strong>Container Validation Lab</strong><span>0.0 Baseline vs. 1.0 Oracle</span></div>
                  <img src="{img_validation}" alt="BoundaryForge Validation Lab" class="shot-sm"/>
                  <p>Audits Harbor container trials alongside real-time semantic mutant rejection replays.</p>
                </div>
                <div class="frame-sm">
                  <div class="frame-bar"><strong>Research Analytics</strong><span>Clear Benchmark Separation</span></div>
                  <img src="{img_analytics}" alt="BoundaryForge Research Analytics" class="shot-sm"/>
                  <p>Separates official competition Click metrics from preliminary research baselines transparently.</p>
                </div>
              </div>
            </div>
            """,
        )
    )

    # ------------------------------------------------------------------ SLIDE 7
    slides.append(
        content_slide(
            bg_inner,
            7,
            "System Architecture & Isolation Boundary",
            "Cleanly layered modular design separating specification synthesis, quality gating, and containerized agent evaluation.",
            """
            <div class="diagram-card">
              <svg viewBox="0 0 1160 315" width="100%" height="302" xmlns="http://www.w3.org/2000/svg" font-family="Calibri, Segoe UI, Arial, sans-serif">
                <defs>
                  <marker id="arrA" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="#1E40AF"/></marker>
                </defs>
                <rect x="18" y="10" width="1124" height="54" rx="10" fill="#EFF6FF" stroke="#1E40AF" stroke-width="1.8"/>
                <text x="38" y="33" font-size="13.5" font-weight="800" fill="#1E3A8A">EXPERIENCE LAYER · AURORA EVALUATION STUDIO</text>
                <text x="38" y="51" font-size="12.5" fill="#334155">Interactive Overview · Repository Explorer · Task Factory · Oracle Inspector · Validation Lab · Analytics · Package Library</text>
                <line x1="580" y1="64" x2="580" y2="88" stroke="#1E40AF" stroke-width="2" marker-end="url(#arrA)"/>

                <rect x="18" y="94" width="256" height="122" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.6"/>
                <text x="34" y="118" font-size="11.5" font-weight="800" fill="#1D4ED8">REPOSITORY GROUNDING</text>
                <text x="34" y="140" font-size="15.5" font-weight="700" fill="#0F172A">Pallets Click 8.5.1</text>
                <text x="34" y="160" font-size="12.5" fill="#475569">Pinned release commit</text>
                <text x="34" y="178" font-size="12.5" fill="#475569">Clean read-only adapter</text>
                <text x="34" y="198" font-size="12.5" fill="#0F766E" font-weight="700">2,357 baseline tests intact</text>
                <line x1="274" y1="155" x2="302" y2="155" stroke="#1E40AF" stroke-width="2" marker-end="url(#arrA)"/>

                <rect x="308" y="94" width="256" height="122" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.6"/>
                <text x="324" y="118" font-size="11.5" font-weight="800" fill="#1D4ED8">STRUCTURAL PROBE</text>
                <text x="324" y="140" font-size="15.5" font-weight="700" fill="#0F172A">AST Signature Analyzer</text>
                <text x="324" y="160" font-size="12.5" fill="#475569">Maps CLI options, groups,</text>
                <text x="324" y="178" font-size="12.5" fill="#475569">prompts &amp; choice types</text>
                <text x="324" y="198" font-size="12.5" fill="#475569">Finds clean hook points</text>
                <line x1="564" y1="155" x2="592" y2="155" stroke="#1E40AF" stroke-width="2" marker-end="url(#arrA)"/>

                <rect x="598" y="94" width="256" height="122" rx="10" fill="#F5F3FF" stroke="#6D28D9" stroke-width="1.8"/>
                <text x="614" y="118" font-size="11.5" font-weight="800" fill="#5B21B6">BEHAVIORAL GRAMMAR</text>
                <text x="614" y="140" font-size="15.5" font-weight="700" fill="#0F172A">Compositional Oracle</text>
                <text x="614" y="160" font-size="12.5" fill="#475569">Jointly compiles spec and</text>
                <text x="614" y="178" font-size="12.5" fill="#475569">independent behavioral checks</text>
                <text x="614" y="198" font-size="12.5" fill="#475569">Zero patch leakage</text>
                <line x1="854" y1="155" x2="882" y2="155" stroke="#1E40AF" stroke-width="2" marker-end="url(#arrA)"/>

                <rect x="888" y="94" width="254" height="122" rx="10" fill="#FFFFFF" stroke="#CBD5E1" stroke-width="1.6"/>
                <text x="904" y="118" font-size="11.5" font-weight="800" fill="#1D4ED8">ADMISSION ENGINE</text>
                <text x="904" y="140" font-size="15.5" font-weight="700" fill="#0F172A">Quality &amp; Fault Filter</text>
                <text x="904" y="160" font-size="12.5" fill="#0F766E" font-weight="700">10/10 valid patches pass</text>
                <text x="904" y="178" font-size="12.5" fill="#DC2626" font-weight="700">20/20 semantic faults fail</text>
                <text x="904" y="198" font-size="12.5" fill="#475569">Blocks weak tasks cleanly</text>

                <line x1="1015" y1="216" x2="1015" y2="236" stroke="#0F766E" stroke-width="2" marker-end="url(#arrA)"/>
                <rect x="18" y="242" width="1124" height="64" rx="10" fill="#ECFDF5" stroke="#0F766E" stroke-width="1.8"/>
                <text x="38" y="266" font-size="13.5" font-weight="800" fill="#065F46">SANDBOX EXECUTION LAYER · HARBOR v0.25.0 LINUX CONTAINERS (DOCKER 29.6.2)</text>
                <text x="38" y="288" font-size="12.5" fill="#0F172A">Untrusted AI coding agents execute strictly inside isolated Linux containers against pinned Click 8.5.1, producing immutable grading rewards.</text>
              </svg>
            </div>
            <div class="trust-callout">
              <strong>Security &amp; Isolation Boundary:</strong> The interactive studio validates known factory artifacts in temporary isolated checkouts, while external candidate evaluation runs strictly inside Harbor Docker containers.
            </div>
            """,
        )
    )

    # ------------------------------------------------------------------ SLIDE 8
    slides.append(
        content_slide(
            bg_inner,
            8,
            "Technologies Used in the Solution",
            "Reliable open-source foundations chosen for deterministic execution and container portability.",
            """
            <div class="grid-2x2">
              <div class="tech-card">
                <div class="tag-pill navy">SYNTHESIS ENGINE</div>
                <h3>Python 3.12 &amp; AST Analysis</h3>
                <ul class="clean-bullets">
                  <li>Standard-library Python AST inspection for safe extension discovery</li>
                  <li>Compositional behavioral grammar engine with deterministic output</li>
                  <li>Isolated temporary repository replay for rapid local quality gating</li>
                  <li>Backward-compatible adapters retained for Toolz &amp; NetworkX baselines</li>
                </ul>
              </div>
              <div class="tech-card">
                <div class="tag-pill blue">COMPULSORY TARGET</div>
                <h3>Pallets Click 8.5.1 &amp; Pytest</h3>
                <ul class="clean-bullets">
                  <li>Pinned upstream open-source CLI framework under BSD-3-Clause</li>
                  <li>Full unmodified upstream regression suite (2,357 baseline tests)</li>
                  <li>End-to-end CLI invocation and shell completion testing support</li>
                  <li>35 automated factory and dashboard QA verification checks</li>
                </ul>
              </div>
              <div class="tech-card">
                <div class="tag-pill teal">EVALUATION HARNESS</div>
                <h3>Harbor v0.25.0 &amp; Docker Linux</h3>
                <ul class="clean-bullets">
                  <li>Containerized evaluation on Docker 29.6.2 Linux environments</li>
                  <li>Complete Harbor specification, Dockerfile, solution script &amp; verifier</li>
                  <li>Deterministic binary reward grading separating baseline from solution</li>
                  <li>Zero external runtime dependencies injected into target repositories</li>
                </ul>
              </div>
              <div class="tech-card">
                <div class="tag-pill slate">PLATFORM &amp; ANALYTICS</div>
                <h3>Streamlit, Altair &amp; Pandas</h3>
                <ul class="clean-bullets">
                  <li>Multi-page Aurora evaluation console for reviewers and engineers</li>
                  <li>Interactive oracle witness inspection and mutant sensitivity analytics</li>
                  <li>Side-by-side candidate replay and one-click package artifact inspection</li>
                  <li>Clean separation of official Track 1 metrics and preliminary studies</li>
                </ul>
              </div>
            </div>
            """,
        )
    )

    # ------------------------------------------------------------------ SLIDE 9
    slides.append(
        content_slide(
            bg_inner,
            9,
            "Estimated Implementation Cost & Efficiency",
            "Zero paid API token costs during benchmark synthesis, with fast local container validation.",
            """
            <div class="grid-3">
              <div class="metric-card">
                <div class="m-num teal">$0</div>
                <h3>Core Synthesis API Cost</h3>
                <p>Deterministic AST probing and compositional grammar generate all 5 tasks and 20 fault probes with zero LLM token fees.</p>
              </div>
              <div class="metric-card">
                <div class="m-num navy">4m 02s</div>
                <h3>End-to-End Factory Run</h3>
                <p>Synthesizes all 5 Click tasks, accepts 10 valid reference/alternative variants, and filters 20 semantic fault probes.</p>
              </div>
              <div class="metric-card">
                <div class="m-num blue">5m 42s</div>
                <h3>10-Trial Harbor Matrix</h3>
                <p>Builds Docker Linux images and runs all 5 baseline and 5 oracle verification trials cleanly under Harbor v0.25.0.</p>
              </div>
            </div>

            <div class="table-panel">
              <h3>Operational Footprint Summary</h3>
              <table class="exec-table compact">
                <thead>
                  <tr><th>Resource Dimension</th><th>Measured Footprint</th><th>Practical Impact</th></tr>
                </thead>
                <tbody>
                  <tr><td>External Runtime Dependencies</td><td>Zero packages added to Click</td><td>Preserves target repository purity inside evaluation containers</td></tr>
                  <tr><td>Deliverable Package Size</td><td>14.83 MB complete release archive</td><td>Self-contained benchmark tasks, verification reports, dashboard &amp; tests</td></tr>
                  <tr><td>Automated Test Suite Time</td><td>43.03 seconds across 35 tests</td><td>Enables rapid continuous validation before every demo or release</td></tr>
                </tbody>
              </table>
            </div>
            """,
        )
    )

    # ------------------------------------------------------------------ SLIDE 10
    slides.append(
        content_slide(
            bg_inner,
            10,
            "Verified Results & Scope Boundaries",
            "Every submitted task achieves exact Baseline (0.0) vs. Oracle (1.0) discrimination inside Harbor v0.25.0 containers.",
            """
            <div class="kpi-ribbon">
              <span class="r-pill teal">Harbor Docker Trials: <strong>10 / 10 Passed</strong></span>
              <span class="r-pill navy">Valid Patches: <strong>10 / 10 Accepted</strong></span>
              <span class="r-pill navy">Semantic Faults: <strong>20 / 20 Rejected</strong></span>
              <span class="r-pill blue">Native Regression: <strong>2,357 Passed · 101 Skipped · 1 Xfailed</strong></span>
            </div>

            <table class="exec-table compact">
              <thead>
                <tr>
                  <th>Benchmark Task</th>
                  <th>Baseline Reward</th>
                  <th>Baseline Feature</th>
                  <th>Baseline Time</th>
                  <th>Oracle Reward</th>
                  <th>Oracle Feature</th>
                  <th>Oracle Time</th>
                  <th>Faults Caught</th>
                </tr>
              </thead>
              <tbody>
                <tr><td><strong>Exclusive Option Groups</strong></td><td>0.0</td><td>0 / 4</td><td>23.6s</td><td><strong>1.0</strong></td><td>4 / 4</td><td>24.1s</td><td><span class="pass-badge">4 / 4</span></td></tr>
                <tr><td><strong>Command Group Aliases</strong></td><td>0.0</td><td>0 / 4</td><td>21.9s</td><td><strong>1.0</strong></td><td>4 / 4</td><td>22.9s</td><td><span class="pass-badge">4 / 4</span></td></tr>
                <tr><td><strong>Dynamic Option Visibility</strong></td><td>0.0</td><td>0 / 4</td><td>24.3s</td><td><strong>1.0</strong></td><td>4 / 4</td><td>27.8s</td><td><span class="pass-badge">4 / 4</span></td></tr>
                <tr><td><strong>Bounded Prompt Retries</strong></td><td>0.0</td><td>0 / 4</td><td>23.6s</td><td><strong>1.0</strong></td><td>4 / 4</td><td>26.7s</td><td><span class="pass-badge">4 / 4</span></td></tr>
                <tr><td><strong>Canonical Choice Aliases</strong></td><td>0.0</td><td>0 / 4</td><td>71.5s</td><td><strong>1.0</strong></td><td>4 / 4</td><td>43.8s</td><td><span class="pass-badge">4 / 4</span></td></tr>
              </tbody>
            </table>

            <div class="scope-box">
              <strong>Scope &amp; Honest Boundaries:</strong> Current structural probes target Python repositories (Pallets Click official; Toolz and NetworkX preliminary). Extending synthesis to TypeScript or C++ requires language-specific AST probes, and live Harbor container grading requires Docker Desktop.
            </div>
            """,
        )
    )

    # ------------------------------------------------------------------ SLIDE 11
    slides.append(
        f"""
    <section class="slide tmpl-closing" style="background-image: url('{bg_slide11}');">
      <div class="thankyou-credit">
        <div class="ty-team">Team Striders · Madugula Vasudha &amp; Phanisri Yemineni</div>
        <div class="ty-proj">BoundaryForge — Coding Task Factory · Pallets Click 8.5.1 + Harbor v0.25.0</div>
      </div>
    </section>
    """
    )

    css = """
    @page { size: 13.333in 7.5in; margin: 0; }
    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 13.333in;
      background: #FFFFFF;
      color: #1E293B;
      font-family: Calibri, "Segoe UI", Arial, sans-serif;
      -webkit-print-color-adjust: exact !important;
      print-color-adjust: exact !important;
    }
    code {
      font-family: Calibri, "Segoe UI", Arial, sans-serif;
      font-weight: 700;
      color: #1E40AF;
      background: #EFF6FF;
      padding: 1px 5px;
      border-radius: 4px;
    }
    .slide {
      width: 13.333in;
      height: 7.5in;
      position: relative;
      overflow: hidden;
      background-size: 100% 100%;
      background-repeat: no-repeat;
      page-break-after: always;
    }
    .slide:last-child { page-break-after: auto; }

    /* Bottom strip matching Innodata official gradient */
    .bottom-strip {
      position: absolute;
      left: 0; right: 0; bottom: 0;
      height: 26px;
      background: linear-gradient(90deg, #2474B5 0%, #597EA5 38%, #A28279 68%, #DF8D49 100%);
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0 38px;
      color: #FFFFFF;
      font-size: 12px;
      font-weight: 600;
    }

    /* Slide 1 strictly preserves upper dark banner and lower white form */
    .cover-lower {
      position: absolute;
      top: 53.5%;
      left: 0; right: 0; bottom: 30px;
      padding: 18px 64px;
      display: flex;
      align-items: center;
    }
    .cover-table { width: 100%; display: flex; flex-direction: column; gap: 18px; }
    .cover-row { display: grid; grid-template-columns: 230px 1fr; align-items: baseline; font-size: 23px; color: #111827; }
    .c-lbl { font-weight: 400; color: #1F2937; }
    .c-val { font-size: 22px; color: #0F172A; line-height: 1.32; }
    .tag-track {
      display: inline-block; margin-left: 14px; font-size: 13px; font-weight: 700;
      color: #1E40AF; background: #DBEAFE; padding: 3px 12px; border-radius: 999px; vertical-align: middle;
    }
    .cover-subline { font-size: 16px; color: #475569; margin-top: 5px; }

    /* Slides 2-10 layout */
    .content-frame {
      position: absolute;
      top: 84px;
      left: 44px;
      right: 44px;
      bottom: 34px;
      display: flex;
      flex-direction: column;
    }
    .section-header {
      padding-bottom: 10px;
      margin-bottom: 14px;
      border-bottom: 1.5px solid #E2E8F0;
      flex-shrink: 0;
    }
    .section-header h2 {
      font-size: 27px;
      font-weight: 700;
      color: #0F172A;
      letter-spacing: -0.015em;
    }
    .section-sub { font-size: 15.5px; color: #475569; margin-top: 3px; }
    .section-body {
      flex: 1;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 14px;
    }

    /* Slide 2 */
    .statement-banner {
      background: #F8FAFC; border: 1px solid #CBD5E1; border-left: 5px solid #1D4ED8;
      border-radius: 8px; padding: 14px 20px; font-size: 17px; line-height: 1.45; color: #0F172A;
    }
    .grid-3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 18px; flex: 1; }
    .pillar-card {
      background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px; padding: 18px 20px;
      display: flex; flex-direction: column; justify-content: space-between;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
    }
    .accent-red { border-top: 4px solid #DC2626; }
    .accent-navy { border-top: 4px solid #1D4ED8; }
    .accent-teal { border-top: 4px solid #0F766E; }
    .pillar-num { font-size: 12px; font-weight: 700; letter-spacing: 0.05em; color: #475569; }
    .pillar-card h3 { font-size: 20px; font-weight: 700; color: #0F172A; margin: 8px 0; }
    .pillar-card p { font-size: 15.5px; color: #334155; line-height: 1.44; }
    .pillar-stat {
      margin-top: 12px; padding-top: 10px; border-top: 1px solid #E2E8F0;
      font-size: 14.5px; color: #0F172A;
    }

    /* Slide 3 */
    .split-2 { display: grid; grid-template-columns: 1.04fr 0.96fr; gap: 20px; flex: 1; }
    .stack-2 { display: flex; flex-direction: column; gap: 14px; justify-content: space-between; }
    .contrast-card, .chart-card {
      background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 10px; padding: 18px 20px;
      display: flex; flex-direction: column; gap: 9px;
    }
    .contrast-card.bad { border-left: 5px solid #DC2626; }
    .contrast-card.good { border-left: 5px solid #1D4ED8; background: #F8FAFC; flex: 1; }
    .contrast-card h3, .chart-card h3 { font-size: 19px; font-weight: 700; color: #0F172A; }
    .contrast-card p, .chart-desc { font-size: 14.8px; color: #334155; line-height: 1.42; }
    .tag-pill {
      display: inline-block; align-self: flex-start; font-size: 11px; font-weight: 700;
      letter-spacing: 0.04em; padding: 3px 10px; border-radius: 999px;
    }
    .tag-pill.red { background: #FEF2F2; color: #B91C1C; }
    .tag-pill.navy { background: #DBEAFE; color: #1E40AF; }
    .tag-pill.blue { background: #E0F2FE; color: #0369A1; }
    .tag-pill.teal { background: #CCFBF1; color: #0F766E; }
    .tag-pill.slate { background: #F1F5F9; color: #334155; }

    .step-pills { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-weight: 700; font-size: 14px; }
    .step-pills.bad span:nth-child(odd) { background: #FEF2F2; color: #991B1B; padding: 4px 10px; border-radius: 6px; }
    .step-pills.good span:nth-child(odd) { background: #DBEAFE; color: #1E3A8A; padding: 4px 10px; border-radius: 6px; }
    .clean-bullets { list-style: none; display: flex; flex-direction: column; gap: 7px; }
    .clean-bullets li { font-size: 14.8px; color: #334155; padding-left: 14px; position: relative; line-height: 1.4; }
    .clean-bullets li::before { content: "•"; color: #1D4ED8; font-weight: 900; position: absolute; left: 0; }

    .bar-group { display: flex; flex-direction: column; gap: 13px; margin: 10px 0; }
    .b-item { display: grid; grid-template-columns: 165px 1fr 56px; align-items: center; gap: 10px; font-size: 14px; }
    .b-bg { height: 18px; background: #F1F5F9; border-radius: 999px; overflow: hidden; }
    .b-fg { height: 100%; border-radius: 999px; }
    .b-fg.navy { background: linear-gradient(90deg, #1E40AF, #2563EB); }
    .b-fg.blue { background: #60A5FA; }
    .b-fg.muted { background: #94A3B8; }
    .b-fg.red { background: #DC2626; }
    .chart-foot { font-size: 13.5px; color: #475569; margin-top: auto; padding-top: 8px; border-top: 1px solid #E2E8F0; }

    /* Tables */
    .exec-table {
      width: 100%; border-collapse: collapse; background: #FFFFFF;
      border: 1px solid #CBD5E1; border-radius: 8px; overflow: hidden; font-size: 14.5px;
    }
    .exec-table th {
      background: #0F172A; color: #FFFFFF; text-align: left; padding: 10px 13px; font-weight: 700; font-size: 13.5px;
    }
    .exec-table td {
      padding: 11px 13px; border-bottom: 1px solid #E2E8F0; color: #1E293B; line-height: 1.38; vertical-align: middle;
    }
    .exec-table tr:last-child td { border-bottom: none; }
    .exec-table.compact td { padding: 9px 12px; font-size: 14px; }
    .pass-badge {
      display: inline-block; background: #ECFDF5; color: #065F46; border: 1px solid #6EE7B7;
      font-weight: 700; font-size: 12.5px; padding: 3px 10px; border-radius: 999px; white-space: nowrap;
    }
    .two-notes { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
    .note-box {
      background: #F8FAFC; border: 1px solid #CBD5E1; border-left: 4px solid #0F766E;
      border-radius: 8px; padding: 10px 14px; font-size: 14.5px; color: #0F172A;
    }

    /* Slide 5 & 7 */
    .diagram-card { background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 10px; padding: 8px 12px; }
    .case-strip {
      background: #F8FAFC; border: 1px solid #CBD5E1; border-left: 5px solid #1D4ED8;
      border-radius: 8px; padding: 12px 18px;
    }
    .case-head { font-size: 15.5px; font-weight: 700; color: #0F172A; margin-bottom: 8px; }
    .case-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; font-size: 14px; color: #334155; }
    .case-grid span { display: block; font-size: 11.5px; font-weight: 700; text-transform: uppercase; color: #1D4ED8; margin-bottom: 2px; }
    .trust-callout {
      background: #EFF6FF; border: 1px solid #BFDBFE; border-left: 5px solid #1E40AF;
      border-radius: 8px; padding: 11px 16px; font-size: 14.5px; color: #1E293B;
    }

    /* Slide 6 Gallery */
    .gallery-grid { display: grid; grid-template-columns: 1.18fr 0.82fr; gap: 16px; flex: 1; }
    .frame-side { display: flex; flex-direction: column; gap: 12px; justify-content: space-between; }
    .frame-main, .frame-sm {
      background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 10px; padding: 10px 12px;
      display: flex; flex-direction: column; gap: 7px;
    }
    .frame-bar { display: flex; justify-content: space-between; align-items: center; font-size: 14px; color: #0F172A; }
    .frame-bar span { font-size: 12px; font-weight: 700; color: #1E40AF; background: #EFF6FF; padding: 2px 9px; border-radius: 999px; }
    .shot-lg { width: 100%; height: 365px; object-fit: cover; object-position: top left; border-radius: 6px; border: 1px solid #E2E8F0; }
    .shot-sm { width: 100%; height: 152px; object-fit: cover; object-position: top left; border-radius: 6px; border: 1px solid #E2E8F0; }
    .frame-main p, .frame-sm p { font-size: 13px; color: #475569; line-height: 1.32; }

    /* Slide 8 */
    .grid-2x2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; flex: 1; }
    .tech-card {
      background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 10px; padding: 18px 20px;
      display: flex; flex-direction: column; gap: 9px;
    }
    .tech-card h3 { font-size: 20px; font-weight: 700; color: #0F172A; }

    /* Slide 9 */
    .metric-card {
      background: #FFFFFF; border: 1px solid #CBD5E1; border-radius: 10px; padding: 20px 22px;
      display: flex; flex-direction: column; gap: 7px;
    }
    .m-num { font-size: 46px; font-weight: 800; letter-spacing: -0.02em; line-height: 1.05; }
    .m-num.teal { color: #0F766E; }
    .m-num.navy { color: #1E3A8A; }
    .m-num.blue { color: #2563EB; }
    .metric-card h3 { font-size: 18.5px; font-weight: 700; color: #0F172A; }
    .metric-card p { font-size: 14.8px; color: #334155; line-height: 1.42; }
    .table-panel h3 { font-size: 17px; font-weight: 700; color: #0F172A; margin-bottom: 8px; }

    /* Slide 10 */
    .kpi-ribbon { display: flex; gap: 10px; flex-wrap: wrap; }
    .r-pill { padding: 6px 14px; border-radius: 999px; font-size: 13.5px; border: 1px solid #CBD5E1; }
    .r-pill.teal { background: #ECFDF5; border-color: #6EE7B7; color: #065F46; }
    .r-pill.navy { background: #EFF6FF; border-color: #93C5FD; color: #1E3A8A; }
    .r-pill.blue { background: #F1F5F9; border-color: #CBD5E1; color: #0F172A; }
    .scope-box {
      background: #FFFBEB; border: 1px solid #FDE68A; border-left: 5px solid #D97706;
      border-radius: 8px; padding: 10px 16px; font-size: 14px; color: #334155; line-height: 1.38;
    }

    /* Slide 11 borderless clean typography matching official Thank You slide */
    .thankyou-credit {
      position: absolute;
      left: 112px;
      bottom: 42px;
      color: #F8FAFC;
      font-size: 16px;
      line-height: 1.42;
      text-shadow: 0 1px 4px rgba(0, 0, 0, 0.55);
    }
    .ty-team { font-weight: 700; font-size: 18px; color: #FFFFFF; }
    .ty-proj { font-size: 15px; color: #E2E8F0; }
    """

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>BoundaryForge — Team Striders Solution Deck</title>
  <style>{css}</style>
</head>
<body>
  {''.join(slides)}
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    html_path = OUT_DIR / "Striders_BoundaryForge_Solution_Deck.html"
    pdf_path = OUT_DIR / "Striders_BoundaryForge_Solution_Deck.pdf"

    html = build_html()
    html_path.write_text(html, encoding="utf-8")
    print(f"Wrote HTML: {html_path} ({html_path.stat().st_size:,} bytes)")

    with tempfile.TemporaryDirectory(prefix="bf_deck_edge_") as tmp_dir:
        cmd = [
            str(EDGE_PATH),
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={tmp_dir}",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"Edge PDF export failed (rc={res.returncode}): {res.stderr}")

    size_mb = pdf_path.stat().st_size / (1024 * 1024)
    print(f"Wrote PDF:  {pdf_path} ({pdf_path.stat().st_size:,} bytes, {size_mb:.2f} MB)")
    if size_mb >= 5.0:
        raise RuntimeError(f"PDF exceeds 5 MB upload limit: {size_mb:.2f} MB")


if __name__ == "__main__":
    main()
