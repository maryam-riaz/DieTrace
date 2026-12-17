# Reading list and citation checks

The [report bibliography](../report/references.bib) holds the publication metadata. The links below identify what each source supports. Machine-specific observations come from the four archived datasets.

## Measurement and inference

- [Saavedra and Smith, IEEE Transactions on Computers, 1995](https://doi.org/10.1109/12.467697) and [Manegold and Boncz, Cache-Memory and TLB Calibration Tool](https://homepages.cwi.nl/~manegold/Calibrator/doc/calibrator.pdf) cover cache and translation measurements.
- [Abel and Reineke, ISPASS 2014](https://doi.org/10.1109/ISPASS.2014.6844475) motivates the replacement experiments. The [authors’ paper](https://embedded.cs.uni-saarland.de/publications/ISPASS14.pdf) provides the method.
- [Abel and Reineke, ISPASS 2020](https://doi.org/10.1109/ISPASS48437.2020.00014) is the published nanoBench paper. The [preprint](https://arxiv.org/abs/1911.03282) appeared in the proposal.
- [Mytkowicz et al., ASPLOS 2009](https://doi.org/10.1145/1508244.1508275) discusses systematic measurement bias. [Bhargava et al., ASPLOS 2008](https://doi.org/10.1145/1346281.1346286) explains nested translation. The latter does not establish the cause of the Windows/Linux timing differences.

## Processor and system documentation

- Intel lists the shared cache capacities for the [i5-8350U](https://www.intel.com/content/www/us/en/products/sku/124969/intel-core-i58350u-processor-6m-cache-up-to-3-60-ghz/specifications.html) and [i3-10110U](https://www.intel.com/content/www/us/en/products/sku/196451/intel-core-i310110u-processor-4m-cache-up-to-4-10-ghz/specifications.html). For L1/L2 geometry and TLB descriptors use the archived CPUID and sysfs output with the [Intel manual](https://cdrdv2-public.intel.com/874240/325462-090-sdm-vol-1-2abcd-3abcd-4.pdf), volume 2. A cache capacity specification does not specify latency.
- Linux documents [perf_event_open](https://man7.org/linux/man-pages/man2/perf_event_open.2.html) and [transparent huge pages](https://www.kernel.org/doc/html/latest/admin-guide/mm/transhuge.html).

## Further reading

[Hennessy and Patterson, sixth edition](https://shop.elsevier.com/books/computer-architecture/hennessy/978-0-12-811905-1), [Drepper, 2007](https://gwern.net/doc/cs/hardware/2007-drepper.pdf) and [Fog’s microarchitecture guide](https://www.agner.org/optimize/microarchitecture.pdf) provide context. The original list also suggested WikiChip, Chips and Cheese and lectures 25–26 and 27–34. These are reading leads only. No numerical result depends on an unspecified review or unavailable slide.
