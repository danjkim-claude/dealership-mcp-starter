# Checkpoints

A working copy of each lab. If a lab goes wrong, load its checkpoint and carry on with the next one:

    uv run lab.py checkpoint lab-2-done

Each folder holds only what that lab changed. The command stacks them in order: start, lab-1-done, lab-2-done,
session-1-done, lab-3-done, lab-4-done. Your own work is copied to `backups/` first.
