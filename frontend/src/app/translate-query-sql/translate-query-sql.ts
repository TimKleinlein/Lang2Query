import { Component, ChangeDetectorRef } from '@angular/core';
import { Router } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-translate-query-sql',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './translate-query-sql.html',
  styleUrl: './translate-query-sql.css'
})
export class TranslateQuerySql {
  sqlQuery = '';
  loading = true;
  error = '';
  passedQuery: any = null;

  constructor(private router: Router, private http: HttpClient, private cdr: ChangeDetectorRef) {
    const nav = this.router.getCurrentNavigation();
    const passedQuery = nav?.extras.state?.['query'];

    if (!passedQuery) {
      this.error = 'No query provided.';
      this.loading = false;
      return;
    }

    this.passedQuery = passedQuery;
    this.translateQuery(passedQuery);
  }

  translateQuery(query: any) {
    this.http.post<any>('http://127.0.0.1:8000/translate_query/', { query }).subscribe({
      next: (res) => {
        this.sqlQuery = res.sql || 'No SQL returned.';
        this.loading = false;
        this.cdr.detectChanges();
      },
      error: (err) => {
        this.error = 'Error translating query.';
        this.loading = false;
        console.error(err);
      }
    });
  }


  backToControlQuery() {

    this.router.navigate(['/control_generated_query'], {
      state: { query: this.passedQuery }
    });
  }
}
