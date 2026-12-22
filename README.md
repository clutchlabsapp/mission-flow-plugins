# mission-flow-plugins

The list of plugins [MissionFlow](https://getmissionflow.org) offers under
**Setup › Plugins › Browse plugins**. It's one file, [`plugins.yaml`](plugins.yaml).

The list holds only what someone needs to browse and choose. Everything else,
such as what a plugin adds and what it asks to do, stays in the plugin's own
`mission-flow-plugin.json`. MissionFlow reads that before installing.

## An entry

```yaml
format: 1
plugins:
  - id: grants
    name: Grant Tracking
    summary: Track funders and the grants they make.
    author: MissionFlow
    category: fundraising
    repo: github.com/owner/repository
    version: v2026.12.21
    commit: 0123456789abcdef0123456789abcdef01234567
    requires: v2026.12.21
```

| Key | What it is |
| --- | --- |
| `id` | The `id` in the plugin's manifest. This is its namespace: everything it adds is named `id__something`. No two plugins may share one, and it can't change later |
| `name` | The `name` in its manifest |
| `summary` | One sentence, up to 140 characters, on what it's for |
| `author` | The `author` in its manifest |
| `category` | One of `fundraising`, `programs`, `events`, `communication`, `integrations`, or `other` |
| `repo` | The repository, which must hold the plugin at its top level. `https` only |
| `version` | The release tag that was reviewed |
| `commit` | The full ID of the commit that tag points to. MissionFlow refuses the plugin if the tag has moved since |
| `requires` | The `minMissionFlowVersion` in its manifest. Leave it out if the manifest has none |

`format` changes only when the shape of the file does.

## Adding or updating a plugin

1. Tag a release of your plugin, and push the tag.
2. Get the commit: `git rev-parse v2026.12.21^{commit}`
3. Add or change the entry in `plugins.yaml`, and open a pull request.

A check compares each entry with the plugin's repository, and refuses an `id`
that's already taken or that MissionFlow keeps for itself. To run it yourself:

```sh
pip install pyyaml
python check.py
```

Someone also reads the plugin's code before the entry is merged.
