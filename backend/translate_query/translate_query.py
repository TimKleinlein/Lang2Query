import warnings
import numpy as np
from collections import defaultdict


def subqueryWriter(subquery):
    if subquery['datatype'] == 'String':
        datatype = 'TEXT'
    elif subquery['datatype'] == 'Integer':
        datatype = 'INTEGER'
    elif subquery['datatype'] == 'Boolean':
        datatype = 'BOOLEAN'
    elif subquery['datatype'] == 'Float':
        datatype = 'FLOAT'
    elif subquery['datatype'] == "":
        if subquery['operator'] != 'exists':
            warnings.warn('Datatype is not allowed to be empty if operator is not "exists". Query is wrong!', category=ValueError)
    
    base_sql = f'WITH ontTable AS \n(SELECT * FROM dataTable WHERE ontology_id = {subquery["ontology_id"]})'
    base_sql = base_sql.replace(f'{subquery["ontology_id"]}', f'"{subquery["ontology_id"]}"')


    # define default False values for components if they are contained in query
    join = False
    where = False
    groupBy = False
    within_frequency = False
    lost_timestamp = False

    # JOIN contained in subquery
    if subquery['value_mode'].startswith('delta'):
        #TODO add warning and return if only delta without time interval is set -> DDOS attack
        join = True

        join_sql = f'''
                    JOIN ontTable b
                    ON a.patient_id = b.patient_id
                    AND a.timestamp != b.timestamp
                    AND (a.timestamp - b.timestamp) > 0
                    '''
        
        if subquery['value_mode'] != 'delta':  # has time interval added
            parts = subquery['value_mode'].lower().split()
            total_days_delta = 0 # calculate time interval days = for now assume only format 1 weeks 2 days
            for i in range(1, len(parts), 2):
                num = int(parts[i])
                unit = parts[i + 1]
                if unit.startswith('week'):
                    total_days_delta += num * 7
                elif unit.startswith('day'):
                    total_days_delta += num
            
            join_sql += f'AND (a.timestamp - b.timestamp) <= {total_days_delta}'

        
    
    if subquery['time_aggregation_method'].startswith('within'):  # within is only with delta when it is "within at least" block. Reason: within only with average. Average with changes (delta) not defined.
        if 'at least' in subquery['time_aggregation_method'] or 'at most' in subquery['time_aggregation_method']:  # at least / most on time interval --> totally different format
            # important: for now we only allow to either set at least or at most! Combination could easily be both implemented but would explode the code...
            within_frequency = True
            join = False  # only with and with_frequency can be true now --> important for concatenation later
            # parse time interval and frequency from String
            # time interval
            parts = subquery['time_aggregation_method'].lower().split()
            total_days = 0 # calculate time interval days = for now assume only format 1 weeks 2 days
            for i in range(1, len(parts), 2):
                try:
                    num = int(parts[i])
                except:
                    continue
                unit = parts[i + 1]
                if unit.startswith('week'):
                    total_days += num * 7
                elif unit.startswith('day'):
                    total_days += num
                else:
                    continue
            # at least
            for ind, w in enumerate(parts):
                if w == 'least':
                    at_least = int(parts[ind + 1])
                elif w == 'most':
                    at_least = int(parts[ind + 1]) + 1 # because we use this at_least to later exclude it in our at_most


            if subquery['value_mode'] == 'absolute':
                within_frequency_sql = f'''
                                        SELECT patient_id, timestamp
                                        FROM (
                                            SELECT
                                                patient_id,
                                                timestamp,
                                                COUNT(*) OVER (
                                                    PARTITION BY patient_id
                                                    ORDER BY timestamp
                                                    RANGE BETWEEN INTERVAL '{total_days} days' PRECEDING AND CURRENT ROW
                                                ) AS freq_count
                                            FROM ontTable 
                                            <ENTER WHERE CLAUSE HERE>
                                        )
                                        WHERE freq_count >= {at_least}
                                        '''
            elif subquery['value_mode'].startswith('delta'):
                if subquery['value_mode'] == ('delta'):
                    warnings.warn('To run a query on delta values within a time interval please define the time interval for the changes to be considered, f.e. daily changes!')
                    return
                # total_days_delta can be copied from above to use for delta calculations
                within_frequency_sql = f'''
                                        SELECT patient_id, timestamp
                                        FROM (
                                            SELECT
                                                patient_id,
                                                timestamp,
                                                COUNT(*) OVER (
                                                    PARTITION BY patient_id
                                                    ORDER BY timestamp
                                                    RANGE BETWEEN INTERVAL '{total_days} days' PRECEDING AND CURRENT ROW
                                                ) AS freq_count
                                                FROM (
                                                    SELECT b.patient_id, MIN(a.timestamp) AS timestamp
                                                    FROM ontTable a
                                                    JOIN ontTable b
                                                    ON a.patient_id = b.patient_id
                                                    AND a.timestamp != b.timestamp
                                                    AND (a.timestamp - b.timestamp) > 0
                                                    AND (a.timestamp - b.timestamp) <= {total_days_delta}
                                                    <ENTER WHERE CLAUSE HERE>
                                                    GROUP BY b.patient_id, b.timestamp
                                                )
                                        )
                                        WHERE freq_count >= {at_least}
                                        '''
            
            if 'at most' in subquery['time_aggregation_method']: # add appropriate filtering at beginning and end of SQL
                within_frequency_sql = ',exclusion_table AS( \n' + within_frequency_sql + f'''
                ) \n SELECT patient_id, timestamp
                FROM ontTable
                WHERE (patient_id, timestamp) NOT IN
                (
                SELECT patient_id, timestamp
                from exclusion_table)'''


        
        else:  # it will be within and average so normal JOIN is doable
            join = True

            join_sql = f'''
                        JOIN ontTable b
                        ON a.timestamp BETWEEN b.timestamp AND b.timestamp + INTERVAL '{subquery['time_aggregation_method'][7:]}'
                        AND a.patient_id = b.patient_id
                        '''


    # WHERE condition
    where_sql = ""  #in the end one has to replace first AND with WHERE

    subquery['value'] = f"'{subquery['value']}'" if isinstance(subquery['value'], str) else subquery['value'] # important for SQL syntax with quotes


    if subquery["time_filter"] != "anytime":
        where = True

        time_filter = subquery["time_filter"]
        conditions = []

        prefix = "a." if join else ""

        if "after" in time_filter:
            conditions.append(f"{prefix}timestamp > '{time_filter['after']}'")

        if "before" in time_filter:
            conditions.append(f"{prefix}timestamp < '{time_filter['before']}'")

        if conditions:
            where_sql += "AND " + " AND ".join(conditions)
    
    if subquery["time_aggregation_method"] == "last":
        where = True

        prefix = "a." if join else ""
        
        where_sql += f"""
          AND {prefix}timestamp >=
          (SELECT max(c.timestamp)
          FROM ontTable c
          WHERE c.patient_id = {prefix}patient_id)
          """
    
    if subquery["time_aggregation_method"] == "first":
        where = True

        prefix = "a." if join else ""
        
        where_sql += f"""
          AND {prefix}timestamp <=
          (SELECT min(c.timestamp)
          FROM ontTable c
          WHERE c.patient_id = {prefix}patient_id)
          """
    
    if subquery['operator'] == 'has_changed':
        where = True
        where_sql += f'\nAND a.value != b.value'
        
    if subquery['operator'] == 'changed_from':
        where = True
        where_sql += f'\nAND CAST(a.value AS {datatype}) != CAST(b.value AS {datatype})'
        where_sql += f'\nAND CAST(b.value AS {datatype}) = {subquery["value"]}'
    
    if subquery['operator'] == 'changed_to':
        where = True
        where_sql += f'\nAND CAST(a.value AS {datatype}) != CAST(b.value AS {datatype})'
        where_sql += f'\nAND CAST(a.value AS {datatype}) = {subquery["value"]}'
    
    if subquery['operator'] in ['=','!=','<','>','>=','<=']:
        if subquery['value_aggregation_method'] == "None":
            where = True
            if subquery['value_mode'] == "absolute":
                where_sql += f'\nAND CAST(value AS {datatype}) {subquery["operator"]} {subquery["value"]}'
            elif subquery['value_mode'].startswith('delta'):
                where_sql += f'\nAND (CAST(a.value AS {datatype}) - CAST(b.value AS {datatype})) {subquery["operator"]} {subquery["value"]}'

        elif subquery['value_aggregation_method'] == 'average':  #GROUP BY is introduced
            groupBy = True
            if join:  # absolute and within without atLeast
                groupBy_sql = f'\nGROUP BY a.patient_id, a.timestamp \nHAVING AVG(CAST(b.value AS {datatype})) {subquery["operator"]} {subquery["value"]}'
            else:  # in this case we will loose timestamp as there is just patient_id left if we look on entire data, absolute and no within (on entire data)
                lost_timestamp = True
                groupBy_sql = f'\nGROUP BY patient_id \nHAVING AVG(CAST(value AS {datatype})) {subquery["operator"]} {subquery["value"]}'
    
    if subquery['operator'] == 'exists':
        # no check for value aggregation mode since average is same as single value check (if one value exists also average does)
        where = True
        prefix = "a." if subquery['value_mode'].startswith("delta") else ""
        where_sql += f'\nAND {prefix}value IS NOT NULL'  # no datatype specified as for exists does not matter

    
    # SELECT part
    if lost_timestamp:
        select_sql = 'SELECT patient_id FROM ontTable\n'
    elif within_frequency:
        select_sql = within_frequency_sql  # in this case we have different structure
    elif not join:
        select_sql = 'SELECT patient_id, timestamp FROM ontTable\n'
    else:
        select_sql = 'SELECT a.patient_id, a.timestamp FROM ontTable a\n'
    

    # at least / at most part
    frequency_condition = False
    if 'at_most' in subquery.keys():
        frequency_condition =  True
    if 'at_least' in subquery.keys():
        if subquery['at_least'] != 1:
            frequency_condition =  True

    # Start building the full SQL
    sql_lines = []

    sql_lines.append(base_sql)  # WITH clause
    sql_lines.append("")  # empty line for separation
    if frequency_condition:
        sql_lines.append(", conditionTable AS (")   # no second WITH but just comma due to syntax
    sql_lines.append(select_sql.strip())  # SELECT clause

    if join:
        for line in join_sql.strip().split('\n'):
            sql_lines.append(line.strip())

    if where:
        # Clean up WHERE clause and ensure newlines before ANDs
        where_sql = where_sql.replace("AND", "WHERE", 1)
        where_lines = [line.strip() for line in where_sql.strip().split('\n')]
        if not within_frequency:
            for line in where_lines:
                sql_lines.append(line)
        else: # in this case we have different structure and replace the WHERE within this structure
            clean_where_sql = where_sql.strip().replace("AND", "WHERE", 1)
            if frequency_condition and 'at most' in subquery['time_aggregation_method']: # for syntax reasons
                within_frequency_sql = within_frequency_sql.replace(",", " WITH ", 1)
            within_frequency_sql = within_frequency_sql.replace("<ENTER WHERE CLAUSE HERE>", clean_where_sql)
            sql_lines.pop(-1)
            for line in within_frequency_sql.strip().split('\n'):
                sql_lines.append(line.strip())
    
    if groupBy:
        groupBy_lines = [line.strip() for line in groupBy_sql.strip().split('\n')]
        for line in groupBy_lines:
            sql_lines.append(line)
    
    if frequency_condition:
        sql_lines.append(")  ")
        sql_lines.append("")

        if 'at_most' in subquery:
            sql_lines.append("SELECT patient_id")
            sql_lines.append("FROM dataTable")
            sql_lines.append("WHERE patient_id NOT IN (")
            sql_lines.append("    SELECT patient_id")
            sql_lines.append("    FROM conditionTable")
            sql_lines.append("    GROUP BY patient_id")
            sql_lines.append(f"    HAVING COUNT(timestamp) > {subquery['at_most']}")
            sql_lines.append(")")

            if 'at_least' in subquery:
                sql_lines.append("AND patient_id IN (")
                sql_lines.append("    SELECT patient_id")
                sql_lines.append("    FROM conditionTable")
                sql_lines.append("    GROUP BY patient_id")
                sql_lines.append(f"    HAVING COUNT(timestamp) >= {subquery['at_least']}")
                sql_lines.append(")")
        
        else:  # only at_least
            sql_lines.append("SELECT patient_id")
            sql_lines.append("FROM conditionTable")
            sql_lines.append("GROUP BY patient_id")
            sql_lines.append(f"HAVING COUNT(timestamp) >= {subquery['at_least']}")


    # Join with newline
    final_return_sql = '\n'.join(sql_lines)
    final_return_sql = final_return_sql.replace('"', "'") # SQL format
    return final_return_sql

#TODO:
# hours and seconds


counter = 0
def sq_resolver(query, needs_timestamp = False):
    global counter
    if 'conditions' not in query.keys():
        if needs_timestamp:  # check if subquery will loose timstamp. If so and later timestamp needed, print WARNING.
            if ('at_least' in query.keys() and query['at_least'] != 1) or 'at_most' in query.keys() or (query['value_aggregation_method']=='average' and query['time_aggregation_method']=='None'):
                raise ValueError(f'The following subquery will lose the timestamp, but a temporal relation is required later. This is not allowed:\n{query}')
        return subqueryWriter(query)
    
    else:
        if needs_timestamp:
            if any(d.get('at_least') != 1 for d in query['temporal_relations']) or any(d.get('at_most') for d in query['temporal_relations']): 
                raise ValueError(f'The following subquery will lose the timestamp, but a temporal relation is required later. This is not allowed:\n{query}')

        conditions_sql = ""
        conditions_with_temporal_relation = list(set([x['source_condition'] for x in query['temporal_relations']] +[x['target_condition'] for x in query['temporal_relations']]))
        sq_without_temporal_relation = []
        sq_with_temporal_relation = []
        mapper_ind_counter = {}
        for ind, sq in enumerate(query['conditions']):
            counter += 1
            if ind not in conditions_with_temporal_relation:
                sq_without_temporal_relation.append(counter)
                conditions_sql += f'\n, sqTable_{counter} AS ({sq_resolver(sq, needs_timestamp=needs_timestamp)})' # give timestamp requirement in function call for later

            else:
                mapper_ind_counter[ind] = counter
                sq_with_temporal_relation.append(counter)
                conditions_sql += f'\n, sqTable_{counter} AS ({sq_resolver(sq, needs_timestamp=True)})' # give timestamp requirement in function call for later
        conditions_sql = conditions_sql.replace(',', 'WITH', 1)

        # now connect subqueries with connector depending on if temporal relation exists
        for sq in sq_without_temporal_relation:
            select_timestamp = ", timestamp " if needs_timestamp else ""  # for later temporal relations
            if query['connecting_operator'] == '$and':
                conditions_sql += f'\nSELECT patient_id{select_timestamp} FROM sqTable_{sq}\n INTERSECT'
            
            elif query['connecting_operator'] == '$or':
                conditions_sql += f'\nSELECT patient_id{select_timestamp} FROM sqTable_{sq}\n UNION'
            
        if sq_without_temporal_relation:
            if query['connecting_operator'] == '$and':
                conditions_sql = conditions_sql[:-10]
            elif query['connecting_operator'] == '$or':
                conditions_sql = conditions_sql[:-6]
        


        if sq_with_temporal_relation:  # now add join from temporal relations
            if sq_without_temporal_relation:
                conditions_sql += f'\n INTERSECT'
            
            # create JOIN list --> group all conditions together where there is a temporal connection: TR:[[1,2], [2,3], [4,5]] and COND: [1,2,3,4,5] --> JOIN_list: [[1,2,3], [4,5]]
            tr = [[x["source_condition"], x["target_condition"]] for x in query["temporal_relations"]]
            cond = conditions_with_temporal_relation

            # Build adjacency list
            graph = defaultdict(list)
            for a, b in tr:
                graph[a].append(b)
                graph[b].append(a)

            # DFS to find connected components
            visited = set()
            join_l = []

            for node in cond:
                if node not in visited:
                    stack = [node]
                    component = []
                    while stack:
                        curr = stack.pop()
                        if curr not in visited:
                            visited.add(curr)
                            component.append(curr)
                            stack.extend(graph[curr])
                    join_l.append(component)
            
            # now i have join list: i first do JOINs now and then add the corresponding WHERE time filters (for each temporal relation)
            for temp_conn_cond in join_l:

                # i wrap the entire JOIN and WHERE statement in a function to call such that i can easily do this with at_least, at_most, and at_most and at_least
                # get the entire string and replace it with
                # 1) the string with HAVING 2) the string with at most 3) a lot

                # for now always select min timestamp for each join group -> assumption that we only have after / within temporal relations -> if we go into the nesting we can always JOIN with the earliest timestamp
                base = f"sqTable_{mapper_ind_counter[temp_conn_cond[0]]}" # otherwise is patient_id ambigous
                timestamp_exprs = ', '.join([f'sqTable_{mapper_ind_counter[t]}.timestamp' for t in temp_conn_cond])
                select_timestamp = f", LEAST({timestamp_exprs}) AS timestamp" if needs_timestamp else ""  # for later temporal relations
                conditions_sql += f'\n SELECT {base}.patient_id{select_timestamp} FROM '
                                
                joins = ' '.join(
                    f"\n JOIN sqTable_{mapper_ind_counter[t]} ON sqTable_{mapper_ind_counter[temp_conn_cond[0]]}.patient_id = sqTable_{mapper_ind_counter[t]}.patient_id"
                    for t in temp_conn_cond[1:]
                )

                conditions_sql += f"{base} {joins}"

                # now add WHERE conditions for temporally connected conditions of this join list block
                conditions_sql += f" \nWHERE"
                
                def get_temporal_condition_sql(diff, cond_pair, mapper_ind_counter):  # helper function to get correct sql for temporal relation
                    left = f"sqTable_{mapper_ind_counter[cond_pair[0]]}"
                    right = f"sqTable_{mapper_ind_counter[cond_pair[1]]}"

                    if diff == "same visit":
                        return f" ({left}.visit_id = {right}.visit_id) AND\n"
                    elif diff == "same time":
                        return f" ({left}.timestamp = {right}.timestamp) AND\n"
                    elif diff == "anytime after":
                        return f" ({left}.timestamp < {right}.timestamp) AND\n"
                    elif diff.startswith("in the following "):
                        interval = diff[len("in the following "):]
                        return f" ({right}.timestamp >= {left}.timestamp AND {right}.timestamp <= {left}.timestamp + INTERVAL '{interval}') AND\n"
                    elif diff.startswith("within "):
                        interval = diff[len("within "):]
                        return (
                            f" ("
                            f"{right}.timestamp >= {left}.timestamp "
                            f"AND {right}.timestamp <= {left}.timestamp + INTERVAL '{interval}' "
                            f"OR "
                            f"{left}.timestamp >= {right}.timestamp "
                            f"AND {left}.timestamp <= {right}.timestamp + INTERVAL '{interval}'"
                            f") AND\n"
                        )
                    else:
                        return ""  # fallback

                
                for cond_pair in tr:
                    if cond_pair[0] in temp_conn_cond: # check if contained in this block
                        for cp in query['temporal_relations']:
                            if cp['source_condition'] == cond_pair[0] and cp['target_condition'] == cond_pair[1]:
                                diff = cp['relationship']
                        conditions_sql += get_temporal_condition_sql(diff, cond_pair, mapper_ind_counter)

                        
                conditions_sql = conditions_sql[:-4]  # kick last AND

                start_index = conditions_sql.rfind(f'SELECT {base}.patient_id{select_timestamp} FROM ')
                string_join_condition = conditions_sql[start_index:]

                # check if at_least or at_most
                at_least = False
                for cond_num in temp_conn_cond:
                    if any(d.get('at_least') and d.get('at_least') != 1 and d.get('source_condition') == cond_num for d in query['temporal_relations']):
                        at_least = True
                
                at_most = False
                for cond_num in temp_conn_cond:
                    if any(d.get('at_most') and d.get('source_condition') == cond_num for d in query['temporal_relations']):
                        at_most = True
                
                at_least_at_most = False
                if at_least and at_most:
                    at_least_at_most = True

                if at_least_at_most:
                    new_string_join_condition = 'SELECT patient_id FROM (\nSELECT patient_id FROM dataTable WHERE patient_id NOT IN( ' + string_join_condition + f'\nGROUP BY {base}.patient_id HAVING '

                    # at most part
                    for cond_pair in tr:
                        if cond_pair[0] in temp_conn_cond: # check if contained in this block
                            for cp in query['temporal_relations']:
                                if cp['source_condition'] == cond_pair[0] and cp['target_condition'] == cond_pair[1] and cp.get('at_most'):
                                    new_string_join_condition += f'COUNT(DISTINCT sqTable_{mapper_ind_counter[cond_pair[0]]}.timestamp) <= {cp.get("at_most")} \nAND '
                    
                    new_string_join_condition = new_string_join_condition[:-5]  # kick last AND

                    new_string_join_condition += ')'

                    # connection via INTERSECT
                    new_string_join_condition += ' INTERSECT \n'
                    
                    # at least part
                    string_join_condition += f'\nGROUP BY {base}.patient_id HAVING '
                
                    for cond_pair in tr:
                        if cond_pair[0] in temp_conn_cond: # check if contained in this block
                            for cp in query['temporal_relations']:
                                if cp['source_condition'] == cond_pair[0] and cp['target_condition'] == cond_pair[1] and cp.get('at_least') and cp.get('at_least')!=1:
                                    string_join_condition += f'COUNT(DISTINCT sqTable_{mapper_ind_counter[cond_pair[0]]}.timestamp) >= {cp.get("at_least")} \nAND '
                    
                    string_join_condition = string_join_condition[:-5]  # kick last AND

                    # connect at least to at most
                    new_string_join_condition += string_join_condition
                    string_join_condition = new_string_join_condition + ')'
                


                elif at_least:
                    string_join_condition += f'\nGROUP BY {base}.patient_id HAVING '
                
                    for cond_pair in tr:
                        if cond_pair[0] in temp_conn_cond: # check if contained in this block
                            for cp in query['temporal_relations']:
                                if cp['source_condition'] == cond_pair[0] and cp['target_condition'] == cond_pair[1] and cp.get('at_least') and cp.get('at_least')!=1:
                                    string_join_condition += f'COUNT(DISTINCT sqTable_{mapper_ind_counter[cond_pair[0]]}.timestamp) >= {cp.get("at_least")} \nAND '
                    
                    string_join_condition = string_join_condition[:-5]  # kick last AND
                
                elif at_most:
                    string_join_condition = 'SELECT patient_id FROM dataTable WHERE patient_id NOT IN( ' + string_join_condition + f'\nGROUP BY {base}.patient_id HAVING '

                    for cond_pair in tr:
                        if cond_pair[0] in temp_conn_cond: # check if contained in this block
                            for cp in query['temporal_relations']:
                                if cp['source_condition'] == cond_pair[0] and cp['target_condition'] == cond_pair[1] and cp.get('at_most'):
                                    string_join_condition += f'COUNT(DISTINCT sqTable_{mapper_ind_counter[cond_pair[0]]}.timestamp) <= {cp.get("at_most")} \nAND '
                    
                    string_join_condition = string_join_condition[:-5]  # kick last AND

                    string_join_condition += ')'
                
                    
                if at_least or at_most or at_least_at_most: #replace join with at_least / at_most JOIN
                    start_index = conditions_sql.rfind(f'SELECT {base}.patient_id{select_timestamp} FROM ')
                    conditions_sql = conditions_sql[:start_index] + string_join_condition


                conditions_sql += f'\n INTERSECT' # add INTERSECT for next join_list element
            
            conditions_sql = conditions_sql[:-11]  # kick last INTERSECT
                

        return conditions_sql