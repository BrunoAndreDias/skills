state lifecycle

List every piece of state the change adds, moves or reads: component and module state, refs, caches, stored records, ids kept for later, flags such as open, adding or editing, subscriptions, timers, async work in flight. Walk each one through the whole life of the thing it describes: created, changed, removed, removed and then added back with the same identity, replaced by another item in the same place, reset, opened a second time, hidden while still mounted, unmounted or closed while work is still running.

Hunt for state that outlives its owner, points at something that is gone, comes back stale, is reset by one screen and left set by another, or dies with a component while the user still needs it, and for results that arrive after their consumer has left.
