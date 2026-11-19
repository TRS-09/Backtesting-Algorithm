year = 0
day = 2
month = 1

format_list = ["","",""]
format_list[day] = "%d"
format_list[month] = "%m"
format_list[year] = "%Y"
 
format = "/".join(format_list)
print(format)