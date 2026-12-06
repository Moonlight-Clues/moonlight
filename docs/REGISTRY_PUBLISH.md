# Publish the Moonlight listing to the MCP registry (AG7, AG7b)

Not a rollback step. Linked from `docs/ROLLBACK.md`, section 5.
The registry listing is `com.moonlightclues/moonlight`, pointing at `https://mcp.moonlightclues.com/mcp`. The name starts with `com.moonlightclues`, so the registry wants proof that Moonlight owns `moonlightclues.com`. The proof is a DNS TXT record on the apex (the registry does not read a name under the apex). A bot does not add this record. A bot does not change DNS. A bot never runs `mcp-publisher login` or `mcp-publisher publish`: a person does, on their own computer, after Kashish has signed the words on `/add` and `/privacy`. CI runs only `mcp-publisher validate` (the registry check job in `tests.yml`); it never logs in and never publishes.

**A. Make the key (Shreshth or Sidha, on their computer, OpenSSL 3).** `key.pem` stays on that computer. It is never committed, pasted into a chat or sent to a bot.

```bash
openssl genpkey -algorithm Ed25519 -out key.pem
```

**B. Print the TXT record.**

```bash
PUBLIC_KEY="$(openssl pkey -in key.pem -pubout -outform DER | tail -c 32 | base64)"
echo "moonlightclues.com. IN TXT \"v=MCPv1; k=ed25519; p=${PUBLIC_KEY}\""
```

**C. Add it at the DNS host** as a TXT record on the apex `moonlightclues.com`, with the value the line above printed: `moonlightclues.com. IN TXT "v=MCPv1; k=ed25519; p=<public key>"`.

**D. Check it is live.** The answer must show the `v=MCPv1; k=ed25519; p=` record. DNS can take a while.

```bash
dig +short TXT moonlightclues.com
```

**E. Set the real version in `server.json`** (it says `0.0.0`, which is not a release), in a pull request Kashish has read. Then check the file.

```bash
mcp-publisher validate
```

**F. Log in with the key, then publish. This is the exact publish command.**

```bash
PRIVATE_KEY="$(openssl pkey -in key.pem -noout -text | grep -A3 "priv:" | tail -n +2 | tr -d ' :\n')"
mcp-publisher login dns --domain moonlightclues.com --private-key "$PRIVATE_KEY"
mcp-publisher publish
```

**G. Check it.** Search the registry for `com.moonlightclues/moonlight`. It must be the only listing under that name. Then, and only then, set `AGENTS_PAGE_ENABLED` on the service (Path A's Cloud Run page, as for any switch). `/add` says this is the one real listing, so it stays off until the listing exists.

To take the listing down, a person republishes with the registry's own status command; that is a decision for Kashish.
