# Trust Seed Living Genome binding

`living_genome.py` binds a Genesis Trust Seed to the public Living Genome
manifest/schema and retains previous bindings for offline rollback.

Commands:

```bash
python3 tools/trust-seed/living_genome.py init \
  --trust /path/to/trust \
  --manifest manifests/living-genome.manifest.json \
  --schema schemas/LivingGenome.schema.json

python3 tools/trust-seed/living_genome.py verify --trust /path/to/trust
python3 tools/trust-seed/living_genome.py update \
  --trust /path/to/trust --manifest /path/to/new-manifest.json
python3 tools/trust-seed/living_genome.py rollback \
  --trust /path/to/trust --update-id <sha-prefix>
python3 tools/trust-seed/living_genome.py revoke \
  --trust /path/to/trust --reason "<reason>"
python3 tools/trust-seed/living_genome.py history --trust /path/to/trust
```

The tool is local and offline. It copies only the public Living Genome
manifest/schema, rejects private-record/credential/administrative-monetary
keys, and never inherits private records, credentials, administrative
permissions, or monetary balances. `aift trust init` invokes the binding
automatically; `aift trust validate` verifies it when present.
