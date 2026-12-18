# Data sources and reuse

The listings and match labels come from the Structured Walmart–Amazon benchmark used by Mudgal et al. in *Deep Learning for Entity Matching: A Design Space Exploration* (SIGMOD 2018).

- [DeepMatcher dataset documentation](https://github.com/anhaidgroup/deepmatcher/blob/master/Datasets.md)
- [Original benchmark distribution](https://pages.cs.wisc.edu/~anhai/data1/deepmatcher_data/Structured/Walmart-Amazon/exp_data/)
- [Magellan Data Repository](https://sites.google.com/site/anhaidgroup/useful-stuff/the-magellan-data-repository)

The four original CSV files are downloaded directly from the university distribution using `python3 scripts/prepare_benchmark.py`. Their checksums are recorded in [benchmark_manifest.json](benchmark_manifest.json). The research records include selected listing fields, masked inputs and the associated benchmark labels.

Catalog evidence comes from the manufacturer, retailer and manual links recorded with each pair. The excerpts use short product names and specifications. The records do not include copies of full catalog pages or manuals. Source URLs and headings identify the material used.

The [DeepMatcher software license](https://github.com/anhaidgroup/deepmatcher/blob/master/LICENSE) is BSD 3-Clause. The dataset documentation and download directory provide research access but do not state separate redistribution terms for the listing data. The source sites retain any applicable rights in their materials. Cite the dataset and catalog providers when reusing the research files, and consult the applicable rights and terms before republishing third-party content.
