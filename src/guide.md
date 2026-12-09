<!--
  This file is the "How to use" section at the top of the website's page.
  Write it like a README: ### for headings (the section itself is the big heading), - for lists, **bold**, [link text](https://...).
  Lines between these comment markers are not shown on the page.
  After editing: commit, push, git pull on the VPS. The page changes at once; the "Last updated" date
  changes after: sudo systemctl restart radikaryo-web
  To add a picture: put the PNG in static/images_how_to/ (for example static/images_how_to/zoom.png) and write
  ![Zoom](/images_how_to/zoom.png)   <- the address always ends in .png (or .jpg/.gif/.svg) and leaves out "static"
-->

RadiKaryo (Radiation-Affected DNA Illustrated with Karyograms)<sup><a id="cite-1" href="#ref-1">[1]</a></sup> is a C++ program that draws one karyogram per cell from 
Standard for DNA Damage (SDD)<sup><a id="cite-2" href="#ref-2">[2]</a></sup> or Standard for DNA Repair (SDR)<sup><a id="cite-3" href="#ref-3">[3]</a></sup> 
data, so you can see at a glance which chromosomes are damaged or mutated.

### Quick start

1. Under **1. Data**, choose **SDD** or **SDR**, then drop your file onto the dashed box, click **Choose File**,
   or paste the file's contents into the text box.
2. Under **2. Genome**, choose **Human**, **Other** or **User-defined** (then also give your cytoband or centromere file).
3. Click **Draw karyograms**.
4. When "Karyograms ready" appears, click **Open karyogram viewer** or **Download summary file**.

### The input section

- **1. Data**
  - **SDD (DNA damage)**: an SDD file, with the DNA damage before repair.
  - **SDR (DNA mutations)**: an SDR file, with the mutations left after DNA repair modeled using MEDRAS-MC<sup><a id="cite-4" href="#ref-4">[4]</a></sup>.
  - Your file or pasted text. If you do both, the file is used and the text box is ignored.
  - **Choose Demo SDD / Choose Demo SDR**: draws an example file at once, with the genome chosen under **2. Genome**, or **Human** if none is chosen.
    Nothing is guessed from the data: if the choice does not match the file, RadiKaryo says so.
- **2. Genome**
  - **Human**: centromeres and cytobands of the T2T-CHM13v2.0 human genome<sup><a id="cite-5" href="#ref-5">[5]</a></sup>. The cytobands are shown in the zoomed view of a chromosome.
  - **Other**: centromeres at 50% of each chromosome's length, no cytobands, for any other genome.
  - **User-defined**: your own cytoband file (centromeres + cytobands) or centromere file (centromeres only), see below.
- **Draw karyograms**: sends the data to the server and runs RadiKaryo. Large files can take a minute or two.

### User-defined genome files

Give **one** file, and say which kind it is:

- **Cytoband file**: draws the centromeres (from its `acen` bands) and the cytobands in the zoomed view.
- **Centromere file**: draws only the centromeres, at their positions in base pairs. No cytobands are drawn.

Both can be downloaded from the UCSC Genome Browser<sup><a id="cite-6" href="#ref-6">[6]</a></sup>
[Table Browser](https://genome.ucsc.edu/cgi-bin/hgTables): choose your genome and assembly, then group
**Mapping and Sequencing**, track **Chromosome Band** (table `cytoBand`) or **Centromeres** (table `centromeres`),
output format **all fields from selected table**, and click **get output**. The same tables are also in each
assembly's download folder (for example `cytoBand.txt.gz`): unzip these first.

The file must be plain text, separated by tabs or commas (.txt, .tsv or .csv). Zipped (.gz) files are not read.
A cytoband file looks like this (chromosome, start, end, band name, Giemsa stain; rows from GRCh38/hg38):

```
chr1    0           2300000     p36.33  gneg
chr1    2300000     5300000     p36.32  gpos25
...
chr1    121700000   123400000   p11.1   acen
chr1    123400000   125100000   q11     acen
```

A centromere file has one or more rows per chromosome (chromosome, start, end); for each chromosome, the
centromere spans from its first start to its last end. Extra columns, such as UCSC's first `bin` column, are fine:

```
chr1    122026459   124932724
chr2    92188145    94090557
```

- Only rows for `chr1`, `chr2`, ..., `chrX` and `chrY` are used; other rows (such as `chrM`, `chrUn_...` or `..._random`)
  are skipped. `chr1` applies to both homologs of chromosome 1.
- Cytobands are stretched to the size of each chromosome in your SDD/SDR file. Your data is never changed.
  RadiKaryo notes which chromosomes differ in size by more than 1%.
- A chromosome missing from your file gets its centromere at 50% of its length.
- Centromeres are taken from the `acen` bands as given in the file: RadiKaryo does not check them.

### The results

- **Open karyogram viewer**: opens the karyograms in a new tab.
- **Download summary file**: a text file with, for each cell, the number of each kind of mutation (SDR)
  or damage (SDD), in total and by chromosome.
- **Notes from RadiKaryo**: warnings about your genome file, for example chromosome sizes that differ from your data.

### Limits and privacy

- Files can be up to 50 MB. For bigger files, use the RadiKaryo program on your own computer.
- A run that takes longer than 5 minutes is stopped.
- Your data and results are kept on the server only to show them to you, and are deleted after 60 minutes.

### Common problems

- **"RadiKaryo could not process this data"**: the messages under it come from RadiKaryo and say what it could not read.
  - **"Expected an SDR file, but the file given is an SDD file"** (or the other way round): choose the other button under **1. Data**.
  - **"Expected a cytoband file, but the file given is a centromere file"** (or the other way round): choose the other kind of file under **2. Genome**.
  - **"... is gzip-compressed"**: unzip the file first and give the .txt file.
- **"The server is busy"**: other people are drawing karyograms. Try again in a minute.
- **"Results no longer available"**: results are deleted after 60 minutes. Run your data again.

### Citations

[1] <span id="ref-1"></span>https://github.com/kildealab/RadiKaryo

[2] <span id="ref-2"></span>Schuemann, J., McNamara, A. L., Warmenhoven, J. W., Henthorn, N. T., Kirkby, K. J., Merchant, M. J., Ingram, S., Paganetti, H., Held, K. D., Ramos-Mendez, J., Faddegon, B., Perl, J., Goodhead, D. T., Plante, I., Rabus, H., Nettelbeck, H., Friedland, W., Kundrát, P., Ottolenghi, A., Baiocco, G., … McMahon, S. J. (2019). A New Standard DNA Damage (SDD) Data Format. Radiation research, 191(1), 76–92. https://doi.org/10.1667/RR15209.1

[3] <span id="ref-3"></span>https://github.com/Zhenlun/generate-standard-DNA-repair-with-medras-mc

[4] <span id="ref-4"></span>https://github.com/sjmcmahon/Medras-MC.git

[5] <span id="ref-5"></span>Nurk, S., Koren, S., Rhie, A., Rautiainen, M., Bzikadze, A. V., Mikheenko, A., … Phillippy, A. M. (2022). The complete sequence of a human genome. Science, 376(6588), 44–53. https://doi.org/10.1126/science.abj6987

[6] <span id="ref-6"></span>Casper, J., Speir, M. L., Raney, B. J., … (2026). The UCSC Genome Browser database: 2026 update. Nucleic Acids Research, 54(D1), D1331–D1335. https://doi.org/10.1093/nar/gkaf1250

Questions or problems: open an issue on [GitHub](https://github.com/kildealab/RadiKaryo)
or contact the [Kildea Lab](https://kildealab.com).
