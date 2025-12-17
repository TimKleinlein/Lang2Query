import { Component, ChangeDetectorRef } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { Router } from '@angular/router';

@Component({
  selector: 'app-generate-query',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './generate-query.html',
  styleUrls: ['./generate-query.css']
})
export class GenerateQuery {
  questionInput = '';
  query = '';
  message = '';
  queryDisplay = '';

  constructor(private http: HttpClient, private router: Router, private cdr: ChangeDetectorRef) { }

  sendQuestion() {
    if (!this.questionInput.trim()) {
      this.message = 'Please enter a question.';
      return;
    }

    const body = {
      question: this.questionInput,
      keyword_extraction_model: 'thewindmom/llama3-med42-8b:latest',    // default
      query_creation_model: 'gpt-oss:120b'
    };

    this.http
      .post<any>('http://127.0.0.1:8000/generate_query/', body)
      //.post<any>('https://prototypes.cosy.bio/querybridge-api/generate_query/', body)
      .subscribe({
        next: (res) => {
          if (res.status === 'success') {
            this.queryDisplay = JSON.stringify(res.query, null, 2); // nicely formatted
            this.query = res.query;
            this.message = 'Query generated successfully.';
            this.cdr.detectChanges();
          } else {
            this.query = '';
            this.queryDisplay = '';
            this.message = 'Unexpected response format.';
          }
        },
        error: (err) => {
          this.query = '';
          this.queryDisplay = '';
          this.message = 'Error: ' + err.message;
        }
      });
  }

  controlQuery() {
    this.router.navigate(['/control_generated_query'], {
      state: { query: this.query } // pass query via router state
    });
  }
}
