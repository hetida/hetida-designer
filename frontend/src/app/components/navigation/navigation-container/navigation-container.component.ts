import { Component, OnInit } from '@angular/core';
import { FormControl } from '@angular/forms';
import { Store } from '@ngrx/store';
import { combineLatest, Observable } from 'rxjs';
import { startWith, switchMap } from 'rxjs/operators';
import { TransformationType } from 'src/app/enums/transformation-type';
import { TransformationActionService } from 'src/app/service/transformation/transformation-action.service';
import { PopoverService } from 'src/app/service/popover/popover.service';
import { AuthService } from '../../../auth/auth.service';
import { TransformationService } from '../../../service/transformation/transformation.service';
import { TransformationState } from '../../../store/transformation/transformation.state';
import {
  selectTagsInUse,
  selectTransformationsByCategory
} from '../../../store/transformation/transformation.selectors';
import { TagConjunction } from 'src/app/model/tags';
import { Transformation } from 'src/app/model/transformation';
import { KeyValue } from '@angular/common';
import { Utils } from '../../../utils/utils';

/**
 * Components and workflows together
 */
const ALL = 'ALL';

type TypeFilter = TransformationType | typeof ALL;

@Component({
  selector: 'hd-navigation-container',
  templateUrl: './navigation-container.component.html',
  styleUrls: ['./navigation-container.component.scss'],
  standalone: false
})
export class NavigationContainerComponent implements OnInit {
  constructor(
    private readonly transformationStore: Store<TransformationState>,
    private readonly transformationService: TransformationService,
    private readonly popoverService: PopoverService,
    private readonly transformationActionService: TransformationActionService,
    private readonly authService: AuthService
  ) {
    this.tagsInUse$ = this.transformationStore.select(selectTagsInUse);
  }

  readonly searchFilter = new FormControl('');
  readonly typeFilter = new FormControl<TypeFilter>(ALL);
  readonly tagFilter = new FormControl<string[]>([]);
  readonly tagConjunctionFilter = new FormControl<TagConjunction>('or');

  readonly showDeprecatedFilter = new FormControl(false);

  readonly tagsInUse$: Observable<string[]>;

  transformationsByCategory: { [category: string]: Transformation[] };

  getFilterState(type: TypeFilter): boolean {
    return this.typeFilter.value === type;
  }

  trackCategory(_index: number, category: any) {
    return category.key;
  }

  ngOnInit(): void {
    this.authService.isAuthenticated$().subscribe(() => {
      this.transformationService.fetchAllTransformations();
    });

    combineLatest([
      this.valuesOf(this.typeFilter),
      this.valuesOf(this.searchFilter),
      this.valuesOf(this.tagFilter),
      this.valuesOf(this.tagConjunctionFilter),
      this.valuesOf(this.showDeprecatedFilter)
    ])
      .pipe(
        switchMap(([type, name, tags, tagConjunction, includeDeprecated]) =>
          this.transformationStore.select(
            selectTransformationsByCategory({
              type: type === ALL ? undefined : type,
              name,
              tags,
              tagConjunction,
              includeDeprecated
            })
          )
        )
      )
      .subscribe(filteredTransformations => {
        this.transformationsByCategory = filteredTransformations;
      });

    this.typeFilter.valueChanges.subscribe(() =>
      this.popoverService.closePopover()
    );
  }

  private valuesOf<T>(control: FormControl<T>): Observable<T> {
    return control.valueChanges.pipe(startWith(control.value));
  }

  newWorkflow(): void {
    this.transformationActionService.newWorkflow();
  }

  newComponent(): void {
    this.transformationActionService.newComponent();
  }

  closePopover(): void {
    this.popoverService.closePopover();
  }

  sortByCategoryAlphabetically(
    categoryA: KeyValue<string, Transformation[]>,
    categoryB: KeyValue<string, Transformation[]>
  ): number {
    return Utils.string.compare(categoryA.key, categoryB.key);
  }
}
