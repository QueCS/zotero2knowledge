# Zotero2Knowledge

Zotero2Knowledge injects local [Zotero](https://www.zotero.org/) Collection attachments into [Open Web UI](https://docs.openwebui.com/)'s Knowledge system for a smoother integration between these tools.

The current implementation creates an Open WebUI Knowledge per Zotero Collection if needed and uploads its content to it if absent and deletes any Open WebUI Knowledge for which no Zotero Collection exists anymore.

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

## To-Do List

- Delete Knowledge-attached files if they are deleted from their corresponding Collection.