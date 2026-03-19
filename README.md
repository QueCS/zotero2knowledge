# Zotero2Knowledge

Zotero2Knowledge is a one-way synchronization tool that automatically updates [Open Web UI](https://docs.openwebui.com/) Knowledges with your local [Zotero](https://www.zotero.org/) Collections, enabling seamless references management and usage within Open Web UI.

## Using the tool through docker

You will need [docker](https://www.docker.com/) to be able to use the `Dockerfile` included in this repository.

Clone the repository at the desired location.
```bash
git clone https://github.com/QueCS/zotero2knowledge.git
```

Hop into it.
```bash
cd zotero2knowledge
```

Adjust `config_example.toml` to fit your setup and rename it to `config.toml`.

Launch the tool using docker. Make sure you replace `$zotero_data_dir` by the actual zotero data directory on your host system (where `zotero.sqlite` is).

```bash
docker run -d -v $zotero_data_dir:$zotero_data_dir \
--restart always \
--name zotero2knowledge \
$(docker build -q .)
```
