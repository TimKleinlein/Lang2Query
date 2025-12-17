import { ComponentFixture, TestBed } from '@angular/core/testing';

import { TranslateQuerySql } from './translate-query-sql';

describe('TranslateQuerySql', () => {
  let component: TranslateQuerySql;
  let fixture: ComponentFixture<TranslateQuerySql>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [TranslateQuerySql]
    })
    .compileComponents();

    fixture = TestBed.createComponent(TranslateQuerySql);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
