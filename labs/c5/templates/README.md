# Workflow templates (copied into *your* repo)

These files are the GitHub Actions workflow for the C5 eval gate. They live
here, not in `.github/workflows` of the course repositories, so nothing runs
on `trapppjawww/fde-labs` or `trapppjawww/fde-learn`.

In a clone or fork that **you** own:

```bash
python scripts/install_workflow.py          # copies into ./.github/workflows/
python scripts/install_workflow.py --dest ~/code/my-c5
```

Then, on your copy, enable Actions if it is a fork (forks start with Actions
disabled). Open a PR that points `experiments/current.json` at the regressing
prompt and you should see the gate go red; switch it to the improved prompt
and it should go green.

The course grades the same steps locally, with no account and no GitHub run:

```bash
python run_ci.py --config experiments/regress.json   # exit 1
python run_ci.py --config experiments/improve.json   # exit 0
```
