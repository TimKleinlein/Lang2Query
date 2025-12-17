import { Component, Input, Output, EventEmitter, ViewChild, ViewChildren, QueryList, ElementRef, AfterViewInit, ChangeDetectorRef } from '@angular/core';
import { JsonPipe, CommonModule, NgTemplateOutlet } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ONTOLOGY_OPTIONS } from '../data/ontology-options';

type Scale = { unit: string | null; allowed_values: string[] | null };
interface OntologyItem {
  name: string;
  scale: Scale;
  description?: string | null;
}

@Component({
  selector: 'app-query',
  imports: [FormsModule, CommonModule],
  templateUrl: './query.html',
  styleUrl: './query.css'
})
export class Query implements AfterViewInit {
  constructor(private cdr: ChangeDetectorRef) { }

  @Input() query!: any;
  @Input() size!: number;
  @Input() index!: number;

  @Output() delete = new EventEmitter<void>();
  @Output() queryChange = new EventEmitter<any>();

  @ViewChildren('arrowbox', { read: ElementRef }) boxes!: QueryList<ElementRef>;
  @ViewChild('arrowCanvas', { static: false }) arrowCanvas!: ElementRef<SVGElement>;

  @ViewChild('boxContainer') boxRef!: ElementRef<HTMLDivElement>;
  isOverflowing = false;


  // Initialize values for subquery
  // Time Filter

  afterDateDisplay: string = '';
  afterDate: string = ''
  beforeDateDisplay: string = ''
  beforeDate: string = ''

  // At Most At Least
  atLeastDisplay: string = ''
  atMostDisplay: string = ''
  atLeast: number = null as any;
  atMost: number = null as any;

  // Time Aggregation
  timeAggregationDisplay: string = '';
  withinWeeks: number = null as any;
  withinDays: number = null as any;
  withinAtLeastDisplay: string = '';
  withinAtMostDisplay: string = ''
  withinAtLeast: number = null as any;
  withinAtMost: number = null as any;


  // Value Aggregation

  // OntologyID
  private ontologyItems: OntologyItem[] = [];
  // Names for the dropdown
  ontologyIdOptions: string[] = [];
  showScale = false;
  selectedScale: Scale | null = null;




  // Value Mode
  valueModeOptions = ['absolute', 'delta'];
  valueModeDisplay: string = 'absolute';
  valueModeWeeks: number = null as any;
  valueModeDays: number = null as any;

  // Operator
  operatorOptions = ['=', '!=', '>', '<', '>=', '<=', 'exists', 'has_changed', 'changed_from', 'changed_to']

  // Value

  // Datatype
  datatypeOptions = ['String', 'Integer', 'Float', 'Boolean']

  // Query connecting operator
  connectingOperatorDisplay: string = '';

  // Temporal relations
  temporalPaths: {
    d: string;
    labelX: number;
    labelY: number;
    relationship: string;
    source_index: number;
    target_index: number;
    weeks: number;
    days: number;
    at_least: number | null;
    at_most: number | null;
  }[] = [];
  showTRInput: boolean = false;
  trMode: 'add' | 'remove' | null = null;
  tempSourceIndex: number | null = null;
  tempTargetIndex: number | null = null;

  // Explain buttons
  showInfo: boolean = false;

  // Zoom query
  zoomedQuery: any = null;
  showOriginal = true; // due to updating the zoomed query after leaving zoom






  // Set inital values
  ngOnInit() {

    // At Least At Most
    if ('at_least' in this.query) {
      this.atLeastDisplay = 'at least'
      this.atLeast = this.query.at_least
    }
    else {
      this.atLeast = null as any;
    }

    if ('at_most' in this.query) {
      this.atMostDisplay = 'at most'
      this.atMost = this.query.at_most
    }
    else {
      this.atMost = null as any;
    }

    // Time Filter
    if (typeof this.query.time_filter === 'object' && this.query.time_filter !== null && 'after' in this.query.time_filter) {
      this.afterDateDisplay = 'after';
    } else {
      this.afterDateDisplay = '';
    }

    if (typeof this.query.time_filter === 'object' && this.query.time_filter !== null && 'after' in this.query.time_filter) {
      this.afterDate = this.query.time_filter.after;
    } else {
      this.afterDate = '';
    }

    if (typeof this.query.time_filter === 'object' && this.query.time_filter !== null && 'before' in this.query.time_filter) {
      this.beforeDateDisplay = 'before';
    } else {
      this.beforeDateDisplay = '';
    }

    if (typeof this.query.time_filter === 'object' && this.query.time_filter !== null && 'before' in this.query.time_filter) {
      this.beforeDate = this.query.time_filter.before;
    } else {
      this.beforeDate = '';
    }


    // Time Aggregation
    if (this.query.time_aggregation_method === 'first') {
      this.timeAggregationDisplay = 'first'
    }
    else if (this.query.time_aggregation_method === 'last') {
      this.timeAggregationDisplay = 'last'
    }

    else if (typeof this.query.time_filter === 'string' && this.query.time_aggregation_method.includes('within')) {
      this.timeAggregationDisplay = 'within'
      if (this.query.time_aggregation_method.includes('week')) {
        const match = this.query.time_aggregation_method.match(/(\d+)\s*week/);
        this.withinWeeks = match ? parseInt(match[1], 10) : 0;
      }
      else {
        this.withinWeeks = 0;
      }
      if (this.query.time_aggregation_method.includes('day')) {
        const match = this.query.time_aggregation_method.match(/(\d+)\s*day/);
        this.withinDays = match ? parseInt(match[1], 10) : 0;
      }
      else {
        this.withinDays = 0;
      }

      if (this.query.time_aggregation_method.includes('at least')) {
        this.withinAtLeastDisplay = 'at least'
        const match = this.query.time_aggregation_method.match(/at least\s+(\d+)\s+times/);
        this.withinAtLeast = match ? parseInt(match[1], 10) : 0;
      }

      if (this.query.time_aggregation_method.includes('at most')) {
        this.withinAtMostDisplay = 'at most'
        const match = this.query.time_aggregation_method.match(/at most\s+(\d+)\s+times/);
        this.withinAtMost = match ? parseInt(match[1], 10) : 0;
      }
    }

    // Connecting Operator
    if ('connecting_operator' in this.query) {
      if (this.query.connecting_operator === "$and") {
        this.connectingOperatorDisplay = "AND"
      }
      else if (this.query.connecting_operator === "$or") {
        this.connectingOperatorDisplay = "OR"
      }
    }

    // Value Mode
    if (typeof this.query.value_mode === 'string' && this.query.value_mode.includes('delta')) {
      this.valueModeDisplay = 'delta'
      if (this.query.value_mode.includes('week')) {
        const match = this.query.value_mode.match(/(\d+)\s*week/);
        this.valueModeWeeks = match ? parseInt(match[1], 10) : 0;
      }
      if (this.query.value_mode.includes('day')) {
        const match = this.query.value_mode.match(/(\d+)\s*day/);
        this.valueModeDays = match ? parseInt(match[1], 10) : 0;
      }
    }


    // Temporal Relations

    // Oontology ID and datatype (scale)
    const raw = localStorage.getItem('ontologyItems');
    if (!raw) {
      this.ontologyItems = [];
      this.ontologyIdOptions = [];
      return;
    }

    try {
      const parsed = JSON.parse(raw);
      if (Array.isArray(parsed)) {
        // keep all fields locally, expose names for the dropdown
        this.ontologyItems = parsed as OntologyItem[];
        this.ontologyIdOptions = this.ontologyItems
          .map(i => i.name)
          .filter((v, idx, arr) => typeof v === 'string' && v.trim() !== '' && arr.indexOf(v) === idx)
          .sort((a, b) => a.localeCompare(b, undefined, { sensitivity: 'base' }));
      } else {
        this.ontologyItems = [];
        this.ontologyIdOptions = [];
      }
    } catch {
      this.ontologyItems = [];
      this.ontologyIdOptions = [];
    }
  }

  // Optional helper if you want the scale for a selected name:
  getScaleForName(name: string) {
    const hit = this.ontologyItems.find(i => i.name === name);
    return hit?.scale ?? null;
  }

  toggleScale() {
    this.showScale = !this.showScale;
    this.selectedScale = this.getScaleForName(this.query.ontology_id);
  }

  onOntologyChanged() {
    this.selectedScale = this.getScaleForName(this.query.ontology_id);
    this.showScale = false;
  }


  // Update variables when action

  // At Least At Most
  onChangeAtLeastDisplay() {
    if (this.atLeastDisplay === 'at least') {
      this.query.at_least = this.atLeast
    }
    else {
      delete this.query.at_least;
    }
  }

  onChangeAtLeast() {
    if (this.atLeastDisplay === 'at least') {
      this.query.at_least = this.atLeast
    }
  }

  onChangeAtMostDisplay() {
    if (this.atMostDisplay === 'at most') {
      this.query.at_most = this.atMost
    }
    else {
      delete this.query.at_most;
    }
  }

  onChangeAtMost() {
    if (this.atMostDisplay === 'at most') {
      this.query.at_most = this.atMost
    }
  }

  // Time Aggregationn Method

  onChangeTimeAggregationDisplay() {
    if (this.timeAggregationDisplay === '') {
      this.query.time_aggregation_method = 'None'
    }
    else if (this.timeAggregationDisplay === 'first') {
      this.query.time_aggregation_method = 'first'
    }
    else if (this.timeAggregationDisplay === 'last') {
      this.query.time_aggregation_method = 'last'
    }
    else if (this.timeAggregationDisplay === 'within') {
      if (this.withinAtLeastDisplay === 'at least' && this.withinAtMostDisplay === 'at most') {
        this.query.time_aggregation_method = `within ${this.withinWeeks} weeks ${this.withinDays} days at least ${this.withinAtLeast} at most ${this.withinAtMost} times`
      }
      else if (this.withinAtLeastDisplay === 'at least' && !(this.withinAtMostDisplay === 'at most')) {
        this.query.time_aggregation_method = `within ${this.withinWeeks} weeks ${this.withinDays} days at least ${this.withinAtLeast} times`
      }
      else if (!(this.withinAtLeastDisplay === 'at least') && this.withinAtMostDisplay === 'at most') {
        this.query.time_aggregation_method = `within ${this.withinWeeks} weeks ${this.withinDays} days at most ${this.withinAtMost} times`
      }
      else {
        this.query.time_aggregation_method = `within ${this.withinWeeks} weeks ${this.withinDays} days`
      }
    }
  }


  //Time Filter
  onChangeDateDisplayAfter() {
    if (this.afterDateDisplay === 'after') {
      if (this.beforeDateDisplay === 'before') {
        this.query.time_filter = { 'before': this.query.time_filter.before, 'after': this.afterDate };
      }
      else { //before was set
        this.query.time_filter = { 'after': this.afterDate };
      }
    }
    else {
      if (this.beforeDateDisplay === 'before') {
        this.query.time_filter = { 'before': this.query.time_filter.before };
      }
      else {
        this.query.time_filter = 'anytime';
      }
    }
  }

  onChangeDateAfter() {
    if (this.afterDateDisplay === 'after') {
      if (this.beforeDateDisplay === 'before') {
        this.query.time_filter = { 'before': this.query.time_filter.before, 'after': this.afterDate };
      }
      else {
        this.query.time_filter = { 'after': this.afterDate };
      }
    }
  }

  onChangeDateDisplayBefore() {
    if (this.afterDateDisplay === 'before') {
      if (this.beforeDateDisplay === 'after') {
        this.query.time_filter = { 'before': this.beforeDate, 'after': this.query.time_filter.after };
      }
      else {
        this.query.time_filter = { 'before': this.beforeDate };
      }
    }
    else {
      if (this.afterDateDisplay === 'after') {
        this.query.time_filter = { 'after': this.query.time_filter.after };
      }
      else {
        this.query.time_filter = 'anytime';
      }
    }
  }

  onChangeDateBefore() {
    if (this.beforeDateDisplay === 'before') {
      if (this.afterDateDisplay === 'after') {
        this.query.time_filter = { 'before': this.beforeDate, 'after': this.query.time_filter.after };
      }
      else {
        this.query.time_filter = { 'before': this.beforeDate };
      }
    }
  }

  // Connecting Operator
  onChangeConnectingOperatorDisplay() {
    if (this.connectingOperatorDisplay == 'AND') {
      this.query.connecting_operator = '$and'
    }
    else if (this.connectingOperatorDisplay == 'OR') {
      this.query.connecting_operator = '$or'
    }
  }

  // Value Mode
  onChangeValueModeDisplay() {
    if (this.valueModeDisplay === 'absolute') {
      this.query.value_mode = 'absolute'
    }
    else if (this.valueModeDisplay === 'delta') {
      if (!this.valueModeWeeks && !this.valueModeDays) {
        this.query.value_mode = 'delta'
      }
      else if (this.valueModeWeeks && !this.valueModeDays) {
        this.query.value_mode = `delta ${this.valueModeWeeks} weeks`
      }
      else if (!this.valueModeWeeks && this.valueModeDays) {
        this.query.value_mode = `delta ${this.valueModeDays} days`
      }
      else {
        this.query.value_mode = `delta ${this.valueModeWeeks} weeks ${this.valueModeDays} days`
      }
    }
  }


  get rectSize(): number {
    return 'conditions' in this.query ? this.size / this.query.conditions.length : this.size;
  }


  isSubquery(): boolean {
    return !('conditions' in this.query)
  }

  hasTempRelation(): boolean {
    return Array.isArray(this.query.temporal_relations) && this.query.temporal_relations.length > 0;
  }


  // Temporal Relation Relationship Change
  getBaseRelationship(relationship: string): string {
    if (relationship.startsWith('within')) return 'within';
    if (relationship.startsWith('in the following')) return 'in the following';
    return relationship; // e.g. 'same time', etc.
  }

  onBaseRelationshipChange(tr: any, base: string): void {
    // If base type does not allow duration, reset weeks/days
    const allowDuration = base === 'within' || base === 'in the following';

    if (!allowDuration) {
      tr.weeks = 0;
      tr.days = 0;
    }

    tr.relationship = this.buildRelationshipString(base, tr.weeks, tr.days);
    this.updateQueryTemporalRelation(tr);
  }


  onDurationChange(tr: any): void {
    const base = this.getBaseRelationship(tr.relationship);

    // Only rebuild the string if durations are valid for the base
    if (base === 'within' || base === 'in the following') {
      tr.relationship = this.buildRelationshipString(base, tr.weeks, tr.days);
      this.updateQueryTemporalRelation(tr);
    }
  }


  buildRelationshipString(base: string, weeks: number, days: number): string {
    const parts: string[] = [base];
    if (weeks) parts.push(`${weeks} weeks`);
    if (days) parts.push(`${days} days`);
    return parts.join(' ');
  }

  updateQueryTemporalRelation(tr: any): void {
    const qtr = this.query.temporal_relations.find(
      (t: any) =>
        t.source_condition === tr.source_index &&
        t.target_condition === tr.target_index
    );
    if (qtr) {
      qtr.relationship = tr.relationship;
      if (!tr.at_least) {
        delete qtr.at_least;
      }
      else { qtr.at_least = tr.at_least; }
      if (!tr.at_most) {
        delete qtr.at_most;
      }
      else { qtr.at_most = tr.at_most; }
    }
  }



  // Add and remove subqueries
  addSubqueryRow() {
    this.query.conditions.push({
      "ontologyID": "",
      "value_mode": "absolute",
      "time_filter": "anytime",
      "time_aggregation_method": "None",
      "value_aggregation_method": "None",
      "operator": "=",
      "value": "",
      "at_least": 1,
      "datatype": "Boolean"
    });
    // Let Angular update the DOM, then recalculate arrows
    setTimeout(() => {
      this.ngAfterViewInit();
    }, 2);
  }

  addSubqueryBox() {
    const original: any = {};

    const leafFields = [
      'ontologyID',
      'value_mode',
      'time_filter',
      'time_aggregation_method',
      'value_aggregation_method',
      'operator',
      'value',
      'datatype',
      'at_least',
      'at_most'
    ];

    for (const key of leafFields) {
      if (key in this.query) {
        original[key] = this.query[key];
        delete this.query[key]; // remove from root
      }
    }

    this.query.conditions = [
      original,
      {
        ontologyID: "",
        value_mode: "absolute",
        time_filter: "anytime",
        time_aggregation_method: "None",
        value_aggregation_method: "None",
        operator: "=",
        value: "",
        at_least: 1,
        datatype: "Boolean"
      }
    ];

    this.query.connecting_operator = "$and";
    this.query.temporal_relations = [];
    this.connectingOperatorDisplay = "AND";
  }


  requestDelete() {
    this.delete.emit();
  }

  removeSubquery(index: number) {


    this.query.conditions.splice(index, 1);

    if (this.query.conditions.length === 1) {
      const flattened = this.query.conditions[0];

      delete this.query['connecting_operator'];
      delete this.query['temporal_relations'];
      delete this.query['conditions'];

      // Copy flattened keys to root
      Object.assign(this.query, flattened);

      this.queryChange.emit(this.query); // Notify parent of update
      this.ngOnInit()
    }
    else {  // look for temporal relations
      if (this.query.temporal_relations.length > 0) {
        // remove temporal relations where this subquery was part of
        for (const tr of this.query.temporal_relations) {
          if (tr.source_condition === index || tr.target_condition === index) {
            this.removeTemporalRelation(tr.source_condition, tr.target_condition)
          }
        }

        // reset index to -1 for all subqueries with changed index which have temporal relations
        this.query.temporal_relations.forEach((tr: any, i: number) => {
          if (tr.source_condition > index) {
            this.query.temporal_relations[i].source_condition -= 1;
          }
          if (tr.target_condition > index) {
            this.query.temporal_relations[i].target_condition -= 1;
          }
        });

        // Let Angular update the DOM, then recalculate arrows
        setTimeout(() => {
          this.ngAfterViewInit();
        }, 2);
      }

    }
  }

  replaceSubquery(index: number, replacement: any) {
    this.query.conditions[index] = replacement;
  }

  // Temporal Relations updates
  // Add and remove temporal relations

  toggleTRInput(mode: 'add' | 'remove') {
    if (this.trMode === mode && this.showTRInput) {
      // Clicking again on same button closes the input
      this.showTRInput = false;
      this.trMode = null;
      this.tempSourceIndex = null;
      this.tempTargetIndex = null;
    } else {
      // Open with new mode
      this.trMode = mode;
      this.showTRInput = true;
      this.tempSourceIndex = null;
      this.tempTargetIndex = null;
    }
  }



  addTemporalRelation(source: number, target: number) {
    const boxArray = this.boxes.toArray();
    const svg = this.arrowCanvas.nativeElement;
    const svgRect = svg.getBoundingClientRect();

    const trRelationship = 'in the following'; // default base value
    const firstBox = boxArray[source].nativeElement;
    const secondBox = boxArray[target].nativeElement;

    const rect1 = firstBox.getBoundingClientRect();
    const rect2 = secondBox.getBoundingClientRect();

    const startX = rect1.left + rect1.width / 2 - svgRect.left + 2;
    const startY = rect1.top - svgRect.top;

    const endX = rect2.left + rect2.width / 2 - svgRect.left - 2;
    const endY = rect2.top - svgRect.top;

    const midY = startY - 12;

    const d = `M ${startX} ${startY}
               L ${startX} ${midY}
               L ${endX} ${midY}
               L ${endX} ${endY}`;

    const labelX = (startX + endX) / 2;
    const labelY = midY - 12;

    // Initially zero
    const weeks = 0;
    const days = 0;
    const at_least = 1;
    const at_most = null;

    const relationship = this.buildRelationshipString(trRelationship, weeks, days);

    this.temporalPaths.push({
      d,
      labelX,
      labelY,
      relationship,
      source_index: source,
      target_index: target,
      weeks,
      days,
      at_least,
      at_most
    });

    this.query.temporal_relations.push({
      relationship,
      source_condition: source,
      target_condition: target
    });
  }


  confirmAddTemporalRelation() {
    if (
      this.tempSourceIndex !== null &&
      this.tempTargetIndex !== null &&
      this.query.conditions?.[this.tempSourceIndex - 1] &&
      this.query.conditions?.[this.tempTargetIndex - 1]
    ) {
      this.addTemporalRelation(this.tempSourceIndex - 1, this.tempTargetIndex - 1);

      // Reset
      this.resetTRInput();
    } else {
      console.warn("Invalid source/target index");
    }
  }

  removeTemporalRelation(source: number, target: number) {
    for (const [index, tr] of this.temporalPaths.entries()) {
      if (tr.source_index === source && tr.target_index === target) {
        this.query.temporal_relations.splice(index, 1);
        break;
      }
    }
    this.ngAfterViewInit()
    console.log(this.temporalPaths)
  }

  confirmRemoveTemporalRelation() {
    if (
      this.tempSourceIndex !== null &&
      this.tempTargetIndex !== null
    ) {
      this.removeTemporalRelation(this.tempSourceIndex - 1, this.tempTargetIndex - 1);
      this.resetTRInput();
    } else {
      console.warn("Invalid source/target index for removal");
    }
  }

  resetTRInput() {
    this.showTRInput = false;
    this.trMode = null;
    this.tempSourceIndex = null;
    this.tempTargetIndex = null;
  }


  // Arrows for Temporal Relation

  ngAfterViewInit() {
    const boxArray = this.boxes.toArray();

    if ('temporal_relations' in this.query) {
      this.temporalPaths = [];

      const svg = this.arrowCanvas.nativeElement;
      const svgRect = svg.getBoundingClientRect();

      for (const tr of this.query.temporal_relations) {
        const firstBox = boxArray[tr.source_condition]?.nativeElement;
        const secondBox = boxArray[tr.target_condition]?.nativeElement;

        if (!firstBox || !secondBox) continue;

        const rect1 = firstBox.getBoundingClientRect();
        const rect2 = secondBox.getBoundingClientRect();

        const startX = rect1.left + rect1.width / 2 - svgRect.left + 2;
        const startY = rect1.top - svgRect.top;

        const endX = rect2.left + rect2.width / 2 - svgRect.left - 2;
        const endY = rect2.top - svgRect.top;

        const midY = startY - 12;

        const d = `M ${startX} ${startY}
                   L ${startX} ${midY}
                   L ${endX} ${midY}
                   L ${endX} ${endY}`;

        const labelX = (startX + endX) / 2;
        const labelY = midY - 12;

        // Parse weeks and days from relationship string
        let weeks = 0, days = 0;
        if (tr.relationship?.includes('week')) {
          const match = tr.relationship.match(/(\d+)\s*week/);
          weeks = match ? parseInt(match[1], 10) : 0;
        }
        if (tr.relationship?.includes('day')) {
          const match = tr.relationship.match(/(\d+)\s*day/);
          days = match ? parseInt(match[1], 10) : 0;
        }

        let at_least: number | null;
        if ('at_least' in tr) {
          at_least = tr.at_least;
        }
        else {
          at_least = null;
        }

        let at_most: number | null;
        if ('at_most' in tr) {
          at_most = tr.at_most;
        }
        else {
          at_most = null;
        }

        this.temporalPaths.push({
          d,
          labelX,
          labelY,
          relationship: tr.relationship,
          source_index: tr.source_condition,
          target_index: tr.target_condition,
          weeks,
          days,
          at_least,
          at_most
        });
      }
    }

    setTimeout(() => this.checkOverflow(), 0);
  }


  // Zoom functions
  openZoom() {
    this.zoomedQuery = this.query; // direct reference, not a copy
  }

  closeZoom() {
    this.zoomedQuery = null;
    console.log(this.atLeastDisplay)
    this.ngOnInit(); // Force refresh on unzoomed variable
  }

  onZoomedQueryChange(updatedQuery: any) {
    this.query = updatedQuery;
    this.queryChange.emit(this.query);
  }



  checkOverflow(): void {
    if (!this.boxRef) return;

    const el = this.boxRef.nativeElement;
    const overflow = el.scrollHeight > el.clientHeight || el.scrollWidth > el.clientWidth;

    if (overflow !== this.isOverflowing) {
      this.isOverflowing = overflow;
      console.warn('[Overflow changed]:', overflow);
      this.cdr.detectChanges(); // Fix the view change in a safe cycle
    }
  }


}


// ISSUE BOARD

// GLOBALLY ALLOW FOR TEXTUAL VIEW
// ADD / REMOVE SUBQUERY WHAT THIS DOES TO EXISTING TR
// UNVEREINBARKEITEN REGELN DEFINIEREN
// Boxes formats
// multiple arrows overlapping temporal relation 12 and 13
// natural text temporal relations when one condition is twice source condition (or target)

// Queries like Father died of chronic renal failure (two ontology concepts: relation father and diesease crf)

// https://docs.tigergraph.com/gui/4.2/graphstudio/build-graph-patterns/visual-query-builder-overview