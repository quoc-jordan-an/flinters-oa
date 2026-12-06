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
