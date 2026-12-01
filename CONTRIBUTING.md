# Työskentelyohjeet

## 1. Ota tehtävä

Merkitse itsesi issuen Assigneeksi ja siirrä kortti taululla **In progress** -sarakkeeseen.

## 2. Tee haara

```bash
git switch main
git pull
git switch -c feature/12-lyhyt-kuvaus
```

Haaran nimen alku kertoo muutoksen tyypin: `feature/`, `fix/`, `docs/` tai `deploy/`.

## 3. Commitoi ja pushaa

```bash
git add .
git commit -m "Add laptop lookup endpoint (#12)"
git push -u origin feature/12-lyhyt-kuvaus
```

## 4. Avaa pull request

1. Paina GitHubissa **Compare & pull request**.
2. Täytä pohja ja kirjoita kuvaukseen `Closes #12`.
3. Valitse yksi tiimiläinen **Revieweriksi**.
4. Siirrä kortti **Review**-sarakkeeseen.

## 5. Merge

Kun PR on hyväksytty, paina **Squash and merge** ja sitten **Delete branch**.

```bash
git switch main
git pull
```