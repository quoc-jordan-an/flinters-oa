1. Agent Mode:
Help me write this rule to .cursor/rules/update_prompt_md.mdc:

Record every AI prompt request as is to PROMPTS.md. Specify which mode it is in when the prompt is asked (plan, ask, debug, etc)

2. Plan Mode:
Help me write a python script called aggregator.py to produce aggregated analytics from a csv file.

The schema of the csv is: 
Column	Type	Description
campaign_id	string	Campaign ID
date	string	Date in YYYY-MM-DD format
impressions	integer	Number of impressions
clicks	integer	Number of clicks
spend	float	Advertising cost (USD)
conversions	integer	Number of conversions

For each campaign_id, compute:
total_impressions
total_clicks
total_spend
total_conversions
CTR = total_clicks / total_impressions
CPA = total_spend / total_conversions
If conversions = 0, ignore or return null for CPA

the output are 2 csvs (top10_ctr.csv, top10_cpa.csv):
1.  Top 10 campaigns with the highest CTR
(schema: campaign_id, total_impressions, total_clicks, total_spend	total_conversions, CTR, CPA)
2. Top 10 campaigns with the lowest CPA (Exclude campaigns with zero conversions)
(schema: campaign_id, total_impressions, total_clicks, total_spend, total_conversions, CTR, CPA)

the input file is ad_data.csv already existed in this folder. It is large (~1GB)
we should get the result by running: python aggregator.py --input ad_data.csv --output results/

set up requirements.txt and a docker file, and a benchmark logs file

in readme, include:
Setup instructions
How to run the program
Libraries used
Processing time for the 1GB file
Peak memory usage (if measured)

3. Plan Mode:
should we use duckdb instead of pandas so that we dont have to store 1GB into memory?

4. Agent Mode:
you forgot the 2 prompts of plan mode should be put in prompts.md as well

5. Agent Mode:
prompt number 4, i didn't write, you wrote it your self, only include a prompt that a human created, add this to the rule as well

6. Ask Mode:
whats the reason behind setting duckdb memory limit to 256mb? what are the tradeoffs, why not set it to 1gb which is the file size, will this effect the processing time of the program?

7. Ask Mode:
you should add the prompt above to prompt.md as well, why isnt this rule being reinforce? why do i keep having to remind you?

8. Agent Mode:
add the two prompts now, i understand that ask mode blocks file editing. Is there any other mode that block file editing as well?

9. Agent Mode:
if  file editing is blocked, the next time, you enter a mode that allows file editing, fill the missing prompts in is that possible?

10. Agent Mode:
256 mb seems like a magic number, make is a constant in the code

11. Agent Mode:
add high level comments of each steps in the code i.e: 1. parse cli argument, 2. setup duckdb etc.

12. Agent Mode:
no need for the numbering in the comments

13. Agent Mode:
the output should be rounded, total_spending and CPA to the hundredth, and CTR to 4 decimal points.

e.g
campaign_id	total_impressions	total_clicks	total_spend	total_conversions	CTR	CPA
CMP042	125000	6250	12500.50	625	0.0500	20.00

and
campaign_id	total_impressions	total_clicks	total_spend	total_conversions	CTR	CPA
CMP007	450000	13500	13500.00	1350	0.0300	10.00

14. Agent Mode:
is it possible to round it in the sql query instead of python? is there any downside to that?

15. Agent Mode:
lets round in both sql and python so that we get the correct output format file, and the sql restult will look nice if someone want to test the query manually

16. Agent Mode:
i ran into memory problems when i run using docker
docker run --rm -v "$PWD":/data aggregator --input /data/ad_data.csv --output /data/results
Traceback (most recent call last):
  File "/app/aggregator.py", line 240, in <module>
    sys.exit(main())
             ^^^^^^
  File "/app/aggregator.py", line 165, in main
    connection.execute(TOTALS_SQL, [str(input_path)])
duckdb.duckdb.OutOfMemoryException: Out of Memory Error: could not allocate block of size 30.5 MiB (221.4 MiB/244.1 MiB used)

the runs in docker are flaky, somtimes there isn't any problem. I'm thinking of increasing the memory limit, but do you have a better solution?

17. Agent Mode:
does it mean we would have to manually raise the limit as the input file gets bigger/harder to aggregate?

18. Agent Mode:
why does this error only shows up when i run using docker? 

docker run --rm -v "$PWD":/data aggregator --input /data/ad_data.csv --output /data/results
Traceback (most recent call last):
  File "/app/aggregator.py", line 240, in <module>
    sys.exit(main())
             ^^^^^^
  File "/app/aggregator.py", line 165, in main
    connection.execute(TOTALS_SQL, [str(input_path)])
duckdb.duckdb.OutOfMemoryException: Out of Memory Error: could not allocate block of size 30.5 MiB (221.4 MiB/244.1 MiB used)

19. Agent Mode:
i know, its the old script, what i meant is that why in the old script, running it using python doesn't encounter that error compare to running using docker, i ran into memory error twice? is there anything i need to configure in the docker file? when duckdb ran out of memory, shouldnt it just write to the temp file?

20. Agent Mode:
can you give a toy example to explain "When the overlap stays a little lower, the same command succeeds. A Docker bind mount reads the file more slowly than a local disk, so those thread buffers stay in use together more often."?

how i understand is that duckdb scan the csv in parralel with 4 thread, the memory is approaching its limit and it needs another 30mb of memory but there isn't one so it fails (shouldnt it use memory from somewhere instead of crashing thr program?)

21. Agent Mode:
i see, so it's the thread count that is the problem? is there a point to setting the memory limit and limit the thread count? just let duckdb use as much resource as the user's machine offers

22. Agent Mode:
is 4 thread a bit too low? if we handle bigger files in the future would this be an isssue and slow down our processing time?

23. Agent Mode:
i really dislike that when duckdb ran out of memory, it just crashed and we have to re run manually. I think we should: implement auto rerun in the script, log the number of retries in benchmark per run, and write to a separate file call error.log for the error message

the number of retries set to be 3. What do you think?

24. Agent Mode:
the retries shouldnt just be for out of memory error, it should be for any error we would retries and print and write the error message to error.log

25. Agent Mode:
can you make it more visiable in the README that ad_data.csv needs to be in the repo root directory?

26. Plan Mode:
create a new folder test/ create a test_aggregator.py and a few small test csv, so i can verify the program works correctly

27. Plan Mode:
update gitignore so that csv test file can start with test_prefix

28. Agent Mode:
update the readme to document how to run the test

29. Agent Mode:
whats the point of test/__init__.py?

30. Agent Mode:
can you put a comment in that file?
also put a comment in each of the test case describing shortly of what each case tests?

31. Agent Mode:
can you update the Processing time for the 1GB file section in the read me? benchmark.log has since then updated greatly
