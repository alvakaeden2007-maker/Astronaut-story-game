// Add to the player character (Blueprint: Add > Interaction). Looks for an IStoryInteractable in
// front of the player every frame, tells the UI what can be used (OnFocusChanged), and binds the
// interact key itself (E by default) - no input assets to set up. While a dialogue is running the
// same key advances it.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "InputCoreTypes.h"
#include "InteractionComponent.generated.h"

class UInputAction;
class UInputMappingContext;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnInteractFocusChanged, UObject*, Target, FText, Prompt);

UCLASS(ClassGroup = (Story), meta = (BlueprintSpawnableComponent))
class STORYGAME_API UInteractionComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UInteractionComponent();

	/** How far in front of the player things can be used (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Interaction")
	float InteractDistance = 220.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Interaction")
	FKey InteractKey = EKeys::E;

	/** Gamepad equivalent. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Interaction")
	FKey InteractGamepadKey = EKeys::Gamepad_FaceButton_Left;

	/** Fires when the thing under the crosshair changes (Target is null when nothing). Bind your
	 *  prompt widget to this. */
	UPROPERTY(BlueprintAssignable, Category = "Interaction")
	FOnInteractFocusChanged OnFocusChanged;

	UFUNCTION(BlueprintCallable, Category = "Interaction")
	void TryInteract();

	UFUNCTION(BlueprintPure, Category = "Interaction")
	UObject* GetFocused() const { return Focused.Get(); }

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UObject* FindInteractable() const;
	void TryBindInput();

	TWeakObjectPtr<UObject> Focused;

	UPROPERTY()
	TObjectPtr<UInputAction> InteractAction;

	UPROPERTY()
	TObjectPtr<UInputMappingContext> InteractContext;

	bool bInputBound = false;
};
