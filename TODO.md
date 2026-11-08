# TODO

## Input tokens

- `{root}` only matches an uppercase drive with a backslash, so `j:\` and `J:/` don't
  match. It is the token-store library's regex (`[A-Z]:\\`).

## Output tokens

- `<root>` is not offered as an output token. It would output the drive, e.g. `J:\`,
  which is not useful in a POSIX path. The old version offered it but it was always
  empty.

## Destination

- Dotted folder names such as `J:\show.v2\shot.v3` are treated as files and give the
  parent folder, because `get_destination` uses `os.path.splitext`.
  `tests/test_destination.py` pins this.
- When the input pattern doesn't match, the input tokens are empty, so the destination
  is just the output text (e.g. `/mnt/`) and Ok will go there.

## Menu check

- The selection is ignored. The menu shows when any selected item is a folder, even
  with files selected too (`scope_selection_media_hub` uses `any`).
