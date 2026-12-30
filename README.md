# Official adm hub Model Bundles

Source repository for official (`@adm/*`) Model Bundles published on [adm hub](https://agentdomainmodel.com), built on the [Agent Domain Model (`adm`)](https://agentdomainmodel.io) standard.

## Layout

Each subdirectory under `bundles/` is a standalone, self-validating `adm` Model Bundle:

```text
bundles/
└── <slug>/
    ├── .adm/model.adm
    ├── bundle.yaml
    ├── README.md
    ├── CHANGELOG.md
    ├── LICENSE
    └── examples/         # optional reference instances (kept outside adm_instances/)
```

## Versioning and Tags

Each bundle is versioned independently using monorepo tags matching `bundle.yaml` `version`:

```text
<slug>/v<semver>
```

For example: `external-fact-driven-coding/v1.0.0`.

## Bundles

| Bundle | Description |
| --- | --- |
| [`bundles/external-fact-driven-coding`](bundles/external-fact-driven-coding) | Track verified facts about uncontrollable external systems, risk-proportional technical decisions, and mechanically verified unidirectional code links. |
