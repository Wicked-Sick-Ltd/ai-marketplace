# Private plugins

`onboarding` and `product-lifecycle` install from `./plugins/` in this public repository. A machine with no GitHub credentials can install those.

`session-lifecycle` and `wizzo-fleet-presence` stay on private repositories. Their skills name private fleet hosts and private control-plane repositories, so this catalogue does not publish the files. `estate-maintenance` stays private for the same reason: the manifest still points at the host repository.

Installing a private entry clones that repository. On a fresh machine that clone fails until Git can authenticate to GitHub.

## A developer machine

```bash
gh auth login
gh auth setup-git
```

`gh auth login` stores your GitHub credentials. `gh auth setup-git` tells git to use them for `https://github.com` clones. After that, install the plugin from the marketplace again.

## A background update

A job that is not an interactive login can use either of these:

- A read-only Wicked Fleet GitHub App token.
- `GITHUB_TOKEN`, when that token can read the private plugin repositories.

Do not commit the token. Pass it only to the process that runs the install.
