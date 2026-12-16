# Uniform masking pilot

These are new, unscored inputs for the existing 20 follow-up pairs. Use them to check the design before selecting a new sample. The published follow-up predictions belong to the original prompts.

Every listing gets the same model-number field, including listings with a blank value. Reviewed codes are deleted from titles without inserting placeholders. The per-listing code inventory includes the original target aliases and additional visible codes such as MP2300BLK and EC-ST65. Product descriptions, sizes and compatibility clues such as LaserJet 4650 can remain. Both catalog versions retain the hidden model-number line. Only the messages array goes to the model.

For future samples, review each listing independently, record its codes by table and listing ID before looking at labels, and reuse the same cleaned listing wherever it appears. An empty code list means no reviewed code needs removal outside the model field. The current inventory is retrospective. Additional code removal changes the available evidence, so differences from previous predictions cannot be attributed solely to mask placement.

The rule predicting Match when both listings have placeholders scored 19/20 originally and 10/20 after redesign. It now always predicts Match. Every pair has the same placeholder locations, so this particular signal carries no class information. Other selection effects remain possible. Reversing all benchmark labels reproduced byte-identical prompt and listing files. No model inference was performed.

After benchmark setup, run `python3 -m scripts.uniform_masks --check` from the repository root to verify the listing and prompt exports and their hashes. Omit `--check` to rebuild. Use a separate schedule and run ID before scoring these inputs. The part-number-first instruction now has fewer visible identifiers to compare, which affects how its results should be interpreted.
