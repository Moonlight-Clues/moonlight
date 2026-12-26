# Moonlight

**What open research records about the medicines for a disease, with the official label beside each one.**

[moonlightclues.com](https://www.moonlightclues.com) · open source (MIT) · hello@moonlightclues.com

> **Not medical advice.** Moonlight is for learning and research. Never start, stop or change any medicine without a doctor.

## What it is

Search a disease and get one page in plain words, with three tabs:

- **Approved:** medicines the database records as approved for the disease. Each card opens the regulator's label, or says that none was found.
- **In trials:** some of the medicines in trials for the disease. Not every trial is listed yet.
- **New clues:** approved medicines that act on a protein linked to the disease, with no trial for it recorded. Things to read about, never treatments.

## Why it matters

Records of approvals, trials and research are public, but they are scattered and written for scientists. Moonlight puts them on one page that a doctor, a researcher or a carer can read, and shows the source behind every card. When a record looks wrong, the card says so, and we report it to the source.

## What it has achieved

**1. A published audit: "Do the labels agree?"**
We checked 4,631 of Moonlight's "Approved" cards, on 1,313 disease pages, against official medicine labels. Where a label could be read (3,934 cards), it at least partly supports the card in 83.2% of cases and fully matches in 25.3%. A computer program read the labels; no doctor has checked its work yet. These figures show how far the database agrees with the labels, not whether any medicine works. The report, data and code are public: [doi.org/10.5281/zenodo.24549100](https://doi.org/10.5281/zenodo.24549100).

**2. Corrections confirmed by Open Targets.**
We reported seven records that listed a medicine as approved for a disease it is not approved for. Open Targets confirmed all seven and corrected them in release 26.12 ([thread 2105](https://community.opentargets.org/t/2105)). This is a correction to their data, not an endorsement of Moonlight.

## Found a wrong medicine?

Open a **"Wrong medicine"** issue, or email hello@moonlightclues.com, with the disease, the medicine, what is wrong and a source if you have one. Please do not send personal health information.

Every correction we have made by hand is in [moonlight/corrections.json](moonlight/corrections.json).

## Run it

```bash
pip install -r requirements.txt
python -m moonlight.trials_fetch      # the trials file (not in git), as pinned in moonlight/trials_pin.json
uvicorn moonlight.api:app --port 8080   # http://localhost:8080
pytest                                  # uses saved answers in fixtures/
```

## Data

These are the sources Moonlight reads, the same list as the site's Sources part of the guide. If a medicine is missing from them, it is missing here.

- **Open Targets**: Diseases, medicines, proteins, links. CC0 1.0.
- **Orphanet**: Rare disease descriptions. Description by Orphanet, a rare-disease database. © INSERM 1999. CC BY 4.0. http://www.orpha.net.
- **NCI Thesaurus**: Disease descriptions. Description by the NCI Thesaurus. CC BY 4.0. National Cancer Institute.
- **ClinicalTrials.gov**: Trials and recruiting status. Terms: [ClinicalTrials.gov terms and conditions](https://clinicaltrials.gov/about-site/terms-conditions).
- **ChEMBL**: Molecule structures for drawings. Drawn by Moonlight from ChEMBL data (CC BY-SA 3.0).
- **UniProt**: What each protein does. Written by UniProt, read through Open Targets. CC BY 4.0.
- **UniProt**: Protein ids, sizes and binding sites. Source: UniProt. CC BY 4.0. Ensembl id from Open Targets.
- **Protein Data Bank**: Lab-measured protein structures. Source: Protein Data Bank, as listed by UniProt. CC0 1.0.
- **ClinGen**: Gene dosage rulings. CC0 1.0.
- **HGNC**: Protein symbols and names. CC0 1.0.
- **AlphaFold**: Predicted protein shapes. Shape from AlphaFold DB, EMBL-EBI. CC BY 4.0. Picture drawn by Moonlight.
- **Reactome**: The pathways each protein takes part in. Source: Reactome, read through Open Targets. CC0 1.0.
- **gnomAD**: How often a gene is found switched off in people. Source: gnomAD, read through Open Targets. CC0 1.0.
- **FDA**: Approvals and boxed warnings, United States. openFDA: CC0 1.0. Labels read on DailyMed. Source: National Library of Medicine. Approval years also read from the FDA Purple Book.
- **EMA**: Approvals, European Union. Source: European Medicines Agency.
- **PMDA**: Approvals, Japan. Public Data License 1.0. Source: Pharmaceuticals and Medical Devices Agency (PMDA) website, linked on each card.

**Records we link to**

These are linked from cards as evidence. Moonlight does not copy their data.

- Therapeutic Target Database
- USAN drug-name finder
- eMC, the UK medicines compendium
- Federal Register
- Company statements

Moonlight is independent of every source above.

## Connect an AI assistant (MCP)

Moonlight has a read-only agent service, so an AI assistant can read its pages.

- **Address:** `https://mcp.moonlightclues.com/mcp` (streamable HTTP).
- **Registry name:** `com.moonlightclues/moonlight` v1.3.0, the one real listing.
- **Tools:** `moonlight_search`, `moonlight_get_disease`, `moonlight_get_medicine`, `moonlight_get_protein`, `moonlight_list_corrections`, `moonlight_get_status`, `moonlight_find_trials`, `moonlight_get_trial`, `moonlight_check_claim` and `moonlight_show_protein_shape`. <!-- UNSIGNED (AG3): tool names, D1 -->
- **The Add page:** [/add](https://moonlightclues.com/add) shows the setup steps for Claude, Claude Code, ChatGPT, VS Code, Cursor and any other assistant, lists the ten tools, and six example prompts.
- **MCP Apps:** in a chat that supports MCP Apps, `moonlight_get_disease`, `moonlight_get_medicine`, `moonlight_find_trials`, `moonlight_check_claim` and `moonlight_show_protein_shape` also show a panel. The text answer is the same with or without it.

The registry file is [server.json](server.json). CI checks it with `mcp-publisher validate`. Nothing in this repository publishes it: a person does, after Kashish signs ([docs/REGISTRY_PUBLISH.md](docs/REGISTRY_PUBLISH.md)).

## Privacy

The agent service counts each call by tool and country, and whether it succeeded. It stores no question text, no addresses and no accounts. The website counts visits with Umami and uses no cookies. Details: [moonlightclues.com/privacy](https://www.moonlightclues.com/privacy). Contact: hello@moonlightclues.com.

## Team and licence

**The SMAKS Project**: Kashish Dugar (product lead), Shreshth Dugar (co-founder and maintainer), Sidha Mogha (design).

Licence: [MIT](LICENSE) © 2026 The SMAKS Project.

See [CONTRIBUTING.md](CONTRIBUTING.md), the [Code of Conduct](CODE_OF_CONDUCT.md) and [GOVERNANCE.md](GOVERNANCE.md).
