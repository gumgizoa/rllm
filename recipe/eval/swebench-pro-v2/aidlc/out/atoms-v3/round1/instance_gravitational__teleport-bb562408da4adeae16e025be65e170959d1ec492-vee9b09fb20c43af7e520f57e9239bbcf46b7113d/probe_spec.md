## Title Add a concurrent fanout buffer for ordered event distribution to multiple consumers


## Description
Teleport needs a reusable buffer utility that can distribute appended events to multiple independent consumers while preserving event order for each consumer. Each consumer should be able to read at its own pace without blocking other consumers, and the buffer should handle slow consumers by retaining backlog temporarily before reporting that the consumer has fallen too far behind. The buffer should also support explicit cursor cleanup, automatic cleanup for leaked cursors, and clear error behavior when a cursor is closed, the buffer is closed, or the backlog grace period is exceeded.

## Requirements
- The package must provide a generic `Buffer[T]` that allows appended events to be read by multiple independent cursors while preserving the order and completeness of events for each cursor.

- The buffer constructor must initialize a buffer using the configuration's `SetDefaults()` method. When unset, the capacity must default to `512`, the grace period must default to `30 seconds`, and the clock must default to a real-time clock.

- Appending one or more items to the buffer must append them in order and make them available to all currently open cursors.

- Each cursor created from the buffer must start reading from the end of the buffer at the time the cursor is created, so it receives only items appended after its creation.

- When a cursor falls behind beyond the configured capacity, the buffer must retain unread backlog temporarily.

- If a cursor is garbage collected without being explicitly closed, its finalizer must release the cursor in the same way as explicitly closing it and decrement unread wait counts for items the cursor has not observed.

- Blocked reads must be woken when more items are appended later, and after the buffer is closed (which permanently closes it and terminates associated cursors) cursor operations must not block or panic.

- The buffer's internal storage must be preallocated with length equal to the configured capacity and the write index must start at `0`, so the first two appended items occupy the first two storage slots.

- Backlog that has not expired must remain readable: appending twice the configured capacity in items and reading them all back without advancing the clock must return every item in order.

## New Interfaces
- Name: `SetDefaults` (method on the configuration type)
- Type: method
- Input: NA
- Output: NA
- Description: Public method that fills unset configuration fields with default values before a buffer is created.

- Name: `Buffer`
- Type: struct
- Input: NA
- Output: NA
- Description: Public generic fanout buffer type that stores appended items and lets multiple cursors consume the event stream independently.

- Name: `TryRead` (method on the cursor type)
- Type: method
- Input: an output slice of items
- Output: the number of items read and an error
- Description: Public method that attempts a non-blocking read from the cursor into the output slice.
