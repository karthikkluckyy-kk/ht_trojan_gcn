# Runtime and failure analysis

Run every script from the repository root. The graph file `data/graphs/graphs_all_v3.pt` is not in the repository; rebuild it first (see the main README).

| File | What |
|---|---|
| `timing.sh` | Times every step of the flow (compile, the three simulations, toggle counts, signal probability, graph building, features) for RS232-T100, BasicRSA-T100 and AES-T100. Output: `times.tsv`, `vcdsize.tsv` in `$R` (default `./timing_out`) |
| `times.tsv`, `vcdsize.tsv` | The measured step times (seconds) and VCD sizes (bytes) used in the paper |
| `infer_time.py` | GCN inference time per design with the saved models (median of 5 runs) |
| `a3.py` | Failure analysis on the unseen circuits (RS232, BasicRSA): feature statistics of Trojan vs. clean gates and the rank of the Trojan gates, from the saved gate scores |
| `a4.py` | Highest-scoring gates on the clean BasicRSA and RS232 chips (false-alarm analysis) |
