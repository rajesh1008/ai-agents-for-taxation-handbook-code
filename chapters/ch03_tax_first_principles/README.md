# Chapter 3: Tax from first principles

- `four_countries.py`: one freelancer's income tax in the US, India,
  the UK and Australia (sources in the module docstring).
- `which_law.py`: resolves the TY2025 standard deduction as of a date
  using `levy.core.authority` (statute beats revenue procedure;
  commentary is never authority).

```bash
python -m chapters.ch03_tax_first_principles.four_countries
python -m chapters.ch03_tax_first_principles.which_law
pytest chapters/ch03_tax_first_principles -q
```
