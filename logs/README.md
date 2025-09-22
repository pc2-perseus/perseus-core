# Log files

In this directory, PERSEUS will place all produced logfiles.

Every day, two logfiles are created (as long as something is logged that day):

1. The production log, containing relevant information for production use ``` 2024-02-19.log ```
2. The development log, containing debugging information ``` 2024-02-19-dev.log ```

It is important to note that the logfiles of today are called differently and will be renamed after the rollover to the
next day's logfile.
Before that rollover, the files are called ``` today.log ``` and ``` today-dev.log ```.
