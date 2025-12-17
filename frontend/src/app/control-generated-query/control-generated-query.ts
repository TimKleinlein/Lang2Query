import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { Query } from '../query/query';


@Component({
  selector: 'app-control-generated-query',
  imports: [Query],
  templateUrl: './control-generated-query.html',
  styleUrl: './control-generated-query.css'
})
export class ControlGeneratedQuery {
  query = {
    "ontology_id": "",
    "value_mode": "absolute",
    "time_filter": "anytime",
    "time_aggregation_method": "None",
    "value_aggregation_method": "None",
    "operator": "",
    "value": "",
    "at_least": 1,
    "datatype": ""
  };
  size = 1500;

  constructor(private router: Router) {
    const nav = this.router.getCurrentNavigation();
    const passedQuery = nav?.extras.state?.['query'];

    if (passedQuery) {
      this.query = passedQuery;
    }
  }

  saveQuery() {
    console.log('Saved query:', this.query);
  }

  replaceSubquery(replacement: any) {
    this.query = replacement;
  }

  getQueryAsText(): string {
    const describeCondition = (cond: any): string => {
      let timeFilter = "";
      let frequency = "";
      let timeAggregation = "";
      let average = "";
      let change = "";
      let change_frequency = "";
      let unit = "";

      if (typeof cond.time_filter === 'object') {
        const before = cond.time_filter.before ? `before ${cond.time_filter.before}` : "";
        const after = cond.time_filter.after ? `after ${cond.time_filter.after}` : "";
        timeFilter = [before, after].filter(Boolean).join(" and ");
      }

      const atLeast = cond.at_least ? `at least ${cond.at_least} x` : "";
      const atMost = cond.at_most ? `at most ${cond.at_most} x` : "";
      frequency = [atLeast, atMost].filter(Boolean).join(" and ");

      if (cond.time_aggregation_method !== 'None') {
        if (cond.time_aggregation_method === "first") timeAggregation = "in their first observation";
        else if (cond.time_aggregation_method === "last") timeAggregation = "in their last observation";
        else timeAggregation = `${cond.time_aggregation_method}`;
      }

      if (cond.value_aggregation_method === "average") average = "an average";
      if (cond.value_mode.startsWith("delta")) {
        change = "change";
        if (cond.value_mode.includes("weeks") || cond.value_mode.includes("days")) {
          change_frequency = cond.value_mode.substring(6);
        }
      }

      if (typeof cond.scale === "string") {
        unit = cond.scale;
      }

      if (cond.operator === "exists") {
        return `${timeFilter} ${frequency} ${timeAggregation} had${cond.value === 'false' ? ' not' : ''} ${average ? 'an average' : 'a'} value for ${change_frequency} ${cond.ontology_id} ${change}`;
      } else if (cond.operator === "has_changed") {
        return `${timeFilter} ${frequency} ${timeAggregation} had ${cond.value === 'true' ? average ? 'an average' : 'a' : 'no'} ${change_frequency} change for ${cond.ontology_id}`;
      } else if (cond.operator === "changed_from") {
        return `${timeFilter} ${frequency} ${timeAggregation} had a ${change_frequency} change in ${cond.ontology_id} from ${cond.value} ${unit}`;
      } else if (cond.operator === "changed_to") {
        return `${timeFilter} ${frequency} ${timeAggregation} had a ${change_frequency} change in ${cond.ontology_id} to ${cond.value} ${unit}`;
      } else if (cond.datatype === "Boolean") {
        return `${timeFilter} ${frequency} ${timeAggregation} had ${cond.value === 'true' ? '' : 'no '}${change_frequency} ${cond.ontology_id} ${change}`;
      }

      return `${timeFilter} ${frequency} ${timeAggregation} had ${average} ${change_frequency} ${cond.ontology_id} ${change} ${cond.operator} ${cond.value} ${unit}`;
    };

    const describeConditions = (query: any, indentLevel = 0, isRoot = false): string => {
      const indent = '  '.repeat(indentLevel);
      const operator = query.connecting_operator === '$or' ? 'or' : 'and';
      const groupLabel = query.connecting_operator === '$or' ? 'who either' : 'who';

      const lines: string[] = [];

      if (isRoot) {
        if (query.conditions) {
          if (!query.conditions[0].conditions) {
            lines.push(`Patients who`)
          } else {
            lines.push(`Patients`)
          }
        } else {
          return `Patients who ${describeCondition(this.query)}`
        }
      } else {
        lines.push(`${indent}${groupLabel}`);
      }

      const orderedIndices = getOrderedConditionIndices(query);

      const targetRelationMap: Record<number, any> = {};
      (query.temporal_relations || []).forEach((rel: any) => {
        targetRelationMap[rel.target_condition] = rel;
      });

      orderedIndices.forEach((condIdx: number, idx: number) => {
        const cond = query.conditions[condIdx];

        if (idx > 0) {
          const relation = targetRelationMap[condIdx];

          let frequencyText = '';
          let relationText = '';

          if (relation) {
            frequencyText = formatTemporalFrequency(relation);
            relationText = formatTemporalRelation(relation);
          }

          // Build full line: operator, optional frequency (in brackets), and relation
          const fullLine = `${indent}${operator}${frequencyText ? ` ${frequencyText}` : ''}${relationText ? ` ${relationText}` : ''}`;
          lines.push(fullLine);
        }


        if (cond.conditions) {
          lines.push(describeConditions(cond, indentLevel + 1, false));
        } else {
          lines.push(`${indent}  ${describeCondition(cond)}`);
        }
      });

      // Clean-up logic here...
      for (let i = 1; i < lines.length; i++) {
        const prevLine = lines[i - 1].trim();
        const currLine = lines[i]; // ← DO NOT trim here
        const currLineTrimmed = currLine.trim();

        const isWho = currLineTrimmed.startsWith('who');
        const isWhoEither = currLineTrimmed.startsWith('who either');
        const isPrevWho = prevLine.startsWith('who') || prevLine.startsWith('who either');

        if ((isWho || isWhoEither) && isPrevWho) {
          lines[i] = lines[i].replace(/^\s*who( either)?\n/, '');
        }
      }

      return lines.join('\n');
    };

    // helper functions for temporal relation display

    const getOrderedConditionIndices = (query: any): number[] => {
      const relations = query.temporal_relations || [];
      const graph: Record<number, number> = {};
      const allNodes = new Set<number>();

      (relations as { source_condition: number; target_condition: number }[]).forEach(
        (rel: { source_condition: number; target_condition: number }) => {
          graph[rel.source_condition] = rel.target_condition;
          allNodes.add(rel.source_condition);
          allNodes.add(rel.target_condition);
        }
      );

      const visited = new Set<number>();
      const chains: number[][] = [];

      allNodes.forEach((start: number) => {
        if (!visited.has(start) && !Object.values(graph).includes(start)) {
          const chain: number[] = [];
          let node: number | undefined = start;

          while (node !== undefined && !visited.has(node)) {
            chain.push(node);
            visited.add(node);
            node = graph[node];
          }

          chains.push(chain);
        }
      });

      const result = chains.flat();
      const allConditionIndices = (query.conditions as any[]).map((_, idx: number): number => idx);
      const missing = allConditionIndices.filter((idx: number) => !result.includes(idx));

      return [...result, ...missing];
    };

    const formatTemporalRelation = (relation: any): string => {
      const rel = relation.relationship;

      if (rel === 'anytime after') {
        return 'after that';
      }

      if (rel === 'same time') {
        return 'at the same time';
      }

      if (rel === 'same visit') {
        return 'at the same visit';
      }

      // For: within x weeks x days OR in the following x weeks x days
      return rel; // unchanged, no brackets
    };

    const formatTemporalFrequency = (relation: any): string => {
      const parts: string[] = [];

      const atLeastDefined = relation.at_least !== undefined;
      const atMostDefined = relation.at_most !== undefined;

      if (atMostDefined) {
        if (atLeastDefined) {
          parts.push(`at least ${relation.at_least}x`);
        }
        parts.push(`at most ${relation.at_most}x`);
      } else if (atLeastDefined && relation.at_least !== 1) {
        parts.push(`at least ${relation.at_least}x`);
      }

      return parts.length ? `(${parts.join(' and ')})` : '';
    };




    return describeConditions(this.query, 0, true);
  }

  translateQuery() {
    this.router.navigate(['/translate_query_sql'], {
      state: { query: this.query }
    });
  }



}
