# aiNOW Product Guide Infographic

A small Python/Pillow renderer used to create the aiNOW product-family map. It reads five groups from `data/products.json` and renders a flat **1080 × 1620 PNG** with product names, concise scopes and status notes.

![aiNOW product-family infographic](sample/ainow-product-guide.png)

## Run locally

Tested with Python 3.14 and Pillow 12.3.0. From the repository directory:

```text
python -m pip install -r requirements.txt
python scripts/render_infographic.py
```

The default data, output and verification paths are resolved relative to the script. You can also run the script by its absolute path from another working directory.

```text
python scripts/render_infographic.py --data data/products.json --output sample/ainow-product-guide.png --receipt .verification/receipt.json
```

Use `--font` and `--font-bold` to select installed font files. The renderer prefers Arial and can fall back to Liberation Sans or DejaVu Sans. Font files are not bundled. Different fonts or longer text can change wrapping; layout checks stop the render if content exceeds the canvas.

## Sample data and product references

Twenty product rows plus the aiNOW umbrella supply twenty-one first-party URLs. These references identify the products represented in the sample. Their scopes and qualifications are also recorded in [the data file](data/products.json).

| Product | Scope in the sample | Availability or review note |
|---|---|---|
| [aiNOW](https://ainow.ge/) | Product-family umbrella | Assess each direction individually |
| [aiCHATS](https://aichats.ge/) | supported customer channels and human handoff | Check current scope and connections |
| [aiCALL](https://aicall.ge/) | inbound calls and approved outbound scenarios | pilot |
| [aiBRAIN](https://aibrain.ge/) | approved business knowledge | pilot |
| [aiCONTENT](https://aicontent.ge/) | reels, posts, captions and scripts | Check current scope and connections |
| [aiWEB](https://aiweb.ge/) | website development and maintenance | Check current scope and connections |
| [aiADS](https://aiads.ge/) | advertising planning and measurement | Check current scope and connections |
| [aiMUSIC](https://aimusic.ge/) | original-music pilot | pilot |
| [iAI](https://iai.ge/) | workspace, with availability marked per feature | features and demos marked individually |
| [aiAPP](https://aiapp.ge/) | iOS and Android development | Check current scope and connections |
| [vibeCODING](https://vibecoding.ge/) | repairs existing AI-built applications | Check current scope and connections |
| [aiSTAFF](https://aistaff.ge/) | recruitment of human AI professionals | Check current scope and connections |
| [aiAUDIT](https://aiaudit.ge/) | diagnostics and scope of a measurable AI task | pilot |
| [aiOFFICE](https://aioffice.ge/) | internal knowledge workflows | pilot |
| [aiDOCS](https://aidocs.ge/) | ledger drafts for accountant review | pilot; accountant review |
| [aiJURIST](https://aijurist.ge/) | legal-source work, drafts for lawyer review | pilot; lawyer review |
| [aiVISION](https://aivision.ge/) | one agreed event using existing cameras | pilot |
| [aiRADAR](https://airadar.ge/) | monitoring agreed public sources | pilot |
| [aiTAXI](https://aitaxi.ge/) | pre-launch fleet and dispatch concept | pre-launch concept |
| [aiSMM](https://aismm.ge/) | unconnected workflow preview | live account connections and publishing not established |
| [aiVIN](https://aivin.ge/) | static demo, bids and auction APIs unconnected | static demo |

## Rendering and rights

Rendering runs locally using the JSON data and installed fonts. The drawing uses one reading column, a white background, dark text, blue product names and thin section rules. Validation checks the product count, unique HTTPS references and text bounds before writing the PNG and local receipt.

The sample is a visual reference. Current product capabilities, feature availability and required connections should be checked on the individual product pages.

See [NOTICE.md](NOTICE.md) for the rights notice. Pillow retains its upstream license.
