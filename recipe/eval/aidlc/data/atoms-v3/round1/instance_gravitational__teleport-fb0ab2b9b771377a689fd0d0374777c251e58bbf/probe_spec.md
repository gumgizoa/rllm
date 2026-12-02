## Title: Utilities package missing circular float64 buffer

### Description
A fixed-size circular buffer for float64 values is absent from the utilities package, making sliding-window numeric calculations unavailable.

## Requirements
- The type must include a method to insert a value. When the buffer has capacity for additional elements, it must store the value. When the buffer is full, it must replace the oldest stored value.
