"""Browse saved entity-matching verdicts without a model server."""

from html import escape
import json

import streamlit as st

from scripts.viewer_records import (
    CONDITIONS, FOLLOW_UP, HELD_OUT, PROMPTS, REPLICATION, REPLICATION_CASES, REPLICATION_CONDITIONS, SONY,
    compare_passes, load_evaluation, load_replication, load_sony, saved_inputs,
)


DEFAULT_INPUTS = {
    REPLICATION: ("approved", "catalog_fuller", ""),
    HELD_OUT: ("approved", "verified_catalog", "hidden"),
    SONY: ("part_number_first", "catalog_number_hidden", "Fuller"),
    FOLLOW_UP: ("part_number_first", "catalog_fuller", ""),
}


def describe_pass(row):
    if row is None:
        return "Missing pass", "—"
    if row.get("status") == "unavailable":
        return "Unavailable", "—"
    ids = row["source_ids"]
    ids = json.loads(ids) if isinstance(ids, str) and ids else ids
    status = row["citation_status"]
    if status == "valid":
        citations = ", ".join(ids)
    elif status == "valid_empty":
        citations = "None cited"
    elif ids:
        citations = f"{', '.join(map(str, ids))} ({status})"
    else:
        citations = "—" if status == "request_failed" else status.replace("_", " ").capitalize()
    return row["verdict"] or "No valid answer", citations


def verdict_table(comparisons, study):
    table = []
    for (prompt, condition, setup), passes in comparisons.items():
        row = {"Prompt": PROMPTS[prompt], "Evidence": CONDITIONS[condition]}
        if study == HELD_OUT:
            row["Listing field"] = setup.capitalize()
        elif study == SONY:
            row["Catalog setup"] = setup
        first, first_ids = describe_pass(passes.get(1))
        second, second_ids = describe_pass(passes.get(2))
        if first == second == "Unavailable":
            comparison = "Unavailable"
        elif {first, second} <= {"Match", "Non-match"}:
            comparison = "Agree" if first == second else "Disagree"
        else:
            comparison = "Incomplete"
        row.update({
            "Pass 1": first, "Cited IDs 1": first_ids, "Pass 2": second, "Cited IDs 2": second_ids,
            "Pass check": comparison,
        })
        table.append(row)
    return table


def comparison_label(comparison, study):
    prompt, condition, setup = comparison
    label = f"{PROMPTS[prompt]} · {CONDITIONS[condition]}"
    if study == HELD_OUT:
        label += f" · Listing field {setup}"
    elif study == SONY:
        label += f" · {setup} catalog setup"
    return label


def render_listing(listing, content, selected_field):
    st.subheader(f"Listing {listing} [{listing}]")
    entries = []
    for line in content.splitlines():
        title, _, value = line.partition(": ")
        if title == "Model number" and selected_field:
            title += " (selected field)"
        shown = escape(value).replace("[hidden]", "<strong>[hidden]</strong>") if value else "—"
        entries.append(f"<dt>{escape(title)}</dt><dd>{shown}</dd>")
    st.html(
        '<dl style="display:grid;grid-template-columns:minmax(5rem,0.75fr) minmax(0,1.25fr);'
        'gap:0.35rem 0.65rem;margin:0;overflow-wrap:anywhere">'
        + "".join(entries) + "</dl>"
    )


def render_evidence(study, pair_id, record, comparisons):
    options = list(comparisons)
    default = DEFAULT_INPUTS[study]
    selected = st.selectbox("Inspect evidence for", options, index=options.index(default) if default in options else 0,
                            format_func=lambda key: comparison_label(key, study), key=f"evidence:{study}:{pair_id}")
    passes = comparisons[selected]
    left, right, excerpt, source, note, target = saved_inputs(study, pair_id, record, selected, passes)
    column_a, column_b, catalog = st.columns([1, 1, 1.25], gap="medium")
    for column, letter, listing in ((column_a, "A", left), (column_b, "B", right)):
        with column, st.container(border=True):
            render_listing(letter, listing, target == letter)
    with catalog, st.container(border=True):
        st.subheader("Catalog excerpt [C]")
        if excerpt:
            if selected[1] == "edited_catalog":
                st.badge("Edited for the experiment", color="orange")
            st.text(excerpt)
        elif note:
            st.warning("Unavailable. This condition was skipped.")
        else:
            st.caption("Listings only. This prompt contained sources A and B.")
        if excerpt or note:
            st.link_button(source["publisher"], source["url"])
            st.caption(source.get("locator") or source["identity_locator"])
            if source.get("verified_url") and source["verified_url"] != source["url"]:
                st.link_button("Corroborating catalog source", source["verified_url"])
        if note:
            st.write(note)


def main():
    st.set_page_config(page_title="Catalog Evidence Audit", layout="wide")
    st.title("Catalog Evidence Audit")
    study_column, pair_column = st.columns([1, 2], gap="medium")
    study = study_column.selectbox("Study", [REPLICATION, HELD_OUT, SONY, FOLLOW_UP])
    try:
        if study == REPLICATION:
            pairs = load_replication()
            scope = pair_column.radio("Browse replication", ["Featured cases", f"All {len(pairs)} pairs"],
                                      horizontal=True)
            featured = scope == "Featured cases"
            options = list(REPLICATION_CASES) if featured else list(pairs)

            def replication_label(pair_id):
                if featured:
                    effect, name, _ = REPLICATION_CASES[pair_id]
                    return f"{effect} · {name}"
                product, record, _ = pairs[pair_id]
                return f"{product} ({record['screening_id']})"

            pair_id = pair_column.selectbox("Product pair", options, format_func=replication_label,
                                           key=f"replication-pair:{scope}")
        else:
            pairs = load_sony() if study == SONY else load_evaluation(study)
            pair_id = pair_column.selectbox("Product pair", list(pairs),
                                           format_func=lambda key: f"{pairs[key][0]} ({key})", key=f"pair:{study}")
        product, record, results = pairs[pair_id]
        answer, = set(row["known_answer"] for row in results)
        st.header(product)
        if study == REPLICATION:
            st.caption(f"{record['screening_id']} · {pair_id} · Run {results[0]['run_id']}")
            if pair_id in REPLICATION_CASES:
                effect, _, explanation = REPLICATION_CASES[pair_id]
                st.markdown(f"**{effect}**")
                st.write(explanation)
        else:
            st.caption(f"{study} · {pair_id}")
        st.badge(f"Benchmark answer · {answer}", color="blue")
        comparisons = compare_passes(results)
        if study == REPLICATION:
            comparisons = dict(sorted(comparisons.items(), key=lambda item: (
                list(PROMPTS).index(item[0][0]),
                REPLICATION_CONDITIONS.index(item[0][1]),
            )))
        render_evidence(study, pair_id, record, comparisons)
        st.subheader("Saved verdicts")
        st.caption("Cited IDs are the sources Qwen reported in each reply.")
        st.dataframe(verdict_table(comparisons, study), hide_index=True, width="stretch")
    except (OSError, ValueError, KeyError, StopIteration) as error:
        st.error(f"Could not load saved results. {error}")


if __name__ == "__main__":
    main()
