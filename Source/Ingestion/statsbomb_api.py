from statsbombpy import sb

print('display.width',200)
comps = sb.competitions()
# print(type(comps))
# comps.to_csv('/home/akarsh/Documents/Data_Engineering/Football_Analytics/Source/Data/statsbomb_data.csv')
# print(comps.columns)
# print(comps.competition_name," ",comps.competition_id," ",comps.season_id)

# matches
matches = sb.matches(competition_id=43,season_id=106)
last = matches.sort_values("match_date").tail(3)
# print(last[["match_id", "match_date", "home_team", "away_team", "home_score", "away_score"]])
# print("COUNT OF MATCHES:-",len(matches['match_id']))

# events
events = sb.events(match_id='3869685')
print("\nevents:", len(events))
print("columns:", len(events.columns))
print(events["type"].value_counts().head(15))
cols = ["period", "minute", "second", "type", "team", "player"]
print(events.sort_values(["period", "minute", "second"])[cols].head(10))
shots = events[events['type'] == 'Shot']
print('Shots',len(shots))