---
name: datamark-charts
description: Choose, adapt and test a Stata chart for a paper on Danish register data. Use when a researcher asks which figure to draw, wants an event study, trend, binned scatter, discontinuity, bar, distribution or similar chart, or wants chart code that runs on Datamark's made-up registers first and on Statistics Denmark's servers later.
---

# Datamark Charts

Help the researcher pick one chart type, adapt its template to their variables, test it on made-up data and hand over a do-file they can run themselves. The picture made on Datamark shows that the code works. It never shows a result.

Read `charts-index.json` beside this file first. It lists 18 chart types: 17 have a do-file, the map has none. All paths in it are relative to its own folder. If you have only this file, the folder is https://zhurt0.github.io/beautiful-danish-data/files/charts/ and the page for people is https://zhurt0.github.io/beautiful-danish-data/datamark/charts.html.

## Ask before choosing

Find out, or ask in one message: the question the figure must answer, the outcome, who is compared with whom, the date or cutoff if there is one, the unit of a row, the years, and where the final code will run. If the researcher has already named a type, check it against `do_not_use_when` and say so if it does not fit.

## Choose the type

| The question | Slug |
|---|---|
| Did it move after an event, and was it flat before? | `event_study` |
| Do groups take different paths after the same event? | `event_lines` |
| How does a gap or effect grow with age or time since the start? | `effect_path` |
| What did the raw monthly numbers do at a date? | `series_shock` |
| How did a level or share change over the years? | `series_trend` |
| What would have happened to this one place? | `synthetic` |
| Does the outcome jump at a cutoff in a rule? | `rd` |
| Do people pile up at a value, or avoid it? | `threshold_density` |
| What shape has the relation between two variables? | `binscatter` |
| Does the outcome rise with an amount, and by group? | `dose_profile` |
| For whom is the effect large? | `coef_groups` |
| How large are a few group means? | `bars` |
| Is the gap the same at the bottom and at the top? | `quantile` |
| Where in the distribution do two groups differ? | `cdf` |
| What do the single values look like in a small sample? | `raincloud` |
| What is a total made of? | `stacked_area` |
| How do named places compare on two measures? | `labelled_scatter` |
| Where is it? | `map`, no template: see `why_no_template` |

Two types often fit. Around an event: `event_study` when there is a comparison group and the size of the effect matters, `event_lines` when the raw paths of a few groups, such as men and women, are the message.

Read the whole entry of the type you choose, and of one alternative. Tell the researcher in two sentences why this type fits and what it cannot show. Name one or two entries of `featured_examples` with their links, so that they can look at published figures: `aea_page` shows the chart, `doi` the paper. Do not copy an image, a caption or code from those papers. Do not collect pages of the AEA site by program: its terms forbid it.

## Fetch and adapt the do-file

1. Copy `do/<slug>.do` and `do/_style.do` into one working folder (from the folder above, or from `datamark-charts.zip`, which unpacks to `datamark-charts/do`). Keep the originals.
2. Read the head of the do-file: the data it needs, the method, and the line CAREFUL.
3. Change only the block CHANGE THESE LINES first. `globals_to_change` lists every line with its example value. `also_edit` names what stands outside the block.
4. Check each file and variable name against `variables.dta` (it comes with the data: register, variable, text or number, meaning and codes), the [Datamark dictionary](https://zhurt0.github.io/beautiful-danish-data/datamark/files.html) or the researcher's own list. Never guess a name, a code or its meaning. If a variable is not in Datamark, say so and stop there: do not invent a column.
5. Keep the checks that stop with STOPPED, and keep `minn`. Ask for the project's own smallest cell and put it there. `synthetic` and `labelled_scatter` use `minpop`.
6. Give the picture its own name in the last line, `st_export`, or it replaces the template's picture.
7. Use only commands that come with Stata. A user command in `optional_user_commands` is an option for researchers who have it on their server.
8. Colours stand in the line `colours` of the block CHANGE THESE LINES; `colours_as_in` names the featured chart they follow, with its full reference. If the figure keeps the form or the colours of a featured chart, tell the researcher to cite that paper and give them `citation` and `doi`; never shorten or invent a reference. Widths, markers and sizes stand in `_style.do`.
9. If the change alters the sample, the comparison group or the method, say it in plain words. Rewrite the head of the file and the note under the picture so that they stay true.

## Test it on Datamark

Use the quick version: 10,000 made-up people, address in `tested.data_url`. Never ask for real register data and never connect to Statistics Denmark.

- Run from an empty Stata: `do <slug>.do "folder with the .dta files" "folder for the picture"`, with `_style.do` in the current folder. In batch mode Stata drops the quotes round a path with a space: put the `do` line into a small do-file and run that.
- Read the whole log. Stata's exit code does not show an error. Look for STOPPED, for `r(` and a number at the start of a line, for unmatched rows after a merge, and for "Smallest number of people behind a point". In the quick version a small group, such as immigrants in one age group, can be too small: narrow the ages or join groups, and say so.
- Check one number of the picture by a second way, for example a plain `summarize`.
- Open the picture. Look for text over data, a cut axis, two groups that look the same in grey, a wrong unit, a note that is no longer true.
- Make one check fail on purpose, such as a year that does not exist, and see that it stops.
- If Stata is not available, say "not run". Do not redraw the chart in another language and call it tested.

## Hand it over

Give the researcher the adapted do-file, `_style.do`, and a short note with:

- the chart type, the question, and what the figure cannot show;
- what was changed from the template, line by line for the globals;
- on which Datamark version and Stata version it ran, or that it was not run;
- what to check at Statistics Denmark: file names, years, text or number types, the education table `hfaudd_levels` (put the project's own table there), Stata version, `minn`;
- what was not tested.

Do not claim a result. Never describe the shape of a Datamark picture as something about Denmark, not even as "suggestive". Leave the line "Made-up data ... The shape is no finding" on every picture made from Datamark; the template writes it by itself and drops it on other data.

Do not say that the output may leave the research server. The templates take out points with few people, but the project's rules and the researcher decide. `raincloud` draws single persons only on made-up data; keep that rule.

Before the code is sent, the skill [Datamark Pre-Upload Review](https://zhurt0.github.io/beautiful-danish-data/datamark/review.html) can check it.
